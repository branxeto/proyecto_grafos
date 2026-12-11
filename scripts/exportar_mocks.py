"""Genera los mocks estáticos del contrato de API en data/mock/, desde la BD y el
planificador real (solo lectura).

- park.json: el contrato de GET /api/park SIN el campo `tipo`. Ese campo es posterior al
  export del diseño, y data/mock/park.json es justamente la entrada que consumió
  design/claude-design-export/; tests/test_api.py comprueba que `tipo` es el único campo
  nuevo que añade la API.
- route_*.json (contrato VIEJO, selección manual por prefijos): los usa el frontend hasta la
  Fase 3b. Ya NO se regeneran (POST /api/route cambió); `exportar_rutas` queda como
  referencia de cómo se produjeron.
- op/route_*.json y op/perfiles.json (contrato de la Fase 3a, OP con puntajes): la salida
  de POST /api/route y GET /api/perfiles, con "_request" para reproducir cada escenario.
  El caso precalculado se arma con la misma función de la API (respuesta_precalculada)
  sobre planificar_op sin límite, que es lo que guarda scripts/precalcular_op.py.

Uso: .venv/bin/python scripts/exportar_mocks.py
"""
import dataclasses
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import datos  # noqa: E402
from api import config  # noqa: E402
from api.app import app, construir_park, respuesta_precalculada  # noqa: E402
from api.planificador import planificar_op  # noqa: E402
from api.planificador import planificar  # noqa: E402

OUT_DIR = "data/mock"
OUT_DIR_OP = os.path.join(OUT_DIR, "op")

# Escenarios del contrato nuevo que pasan por la API en vivo (TestClient).
ESCENARIOS_OP = {
    "route_ok_vivo.json": {"fecha": "2026-11-03", "hora_inicio": "20:00", "perfil": "joven"},
    "route_sin_tiempo.json": {
        "fecha": "2026-11-02", "hora_inicio": "20:59", "perfil": "grupo_familiar",
    },
    "route_hora_invalida.json": {"fecha": "2026-11-01", "hora_inicio": "05:00"},
}
# Precalculado: perfil por defecto; 19:58 se redondea hacia arriba a 20:00.
ESCENARIO_PRECALCULADO = {"fecha": "2026-11-02", "hora_inicio": "19:58", "clave": "20:00"}

ESCENARIOS = {
    "route_ok.json": {
        "fecha": "2026-11-01",
        "hora_inicio": "10:00",
        "seleccion_nombres": [
            "Horse-Drawn Streetcars",
            "Big Thunder Mountain",
            "Thunder Mesa Riverboat Landing",
            "Pirates of the Caribbean",
            "Adventure Isle",
            "Peter Pan's Flight",
            "\"it's a small world\"",
            "Star Wars Hyperspace Mountain",
        ],
    },
    "route_parcial.json": {
        "fecha": "2026-11-02",
        "hora_inicio": "19:00",
        "seleccion_nombres": [
            "Horse-Drawn Streetcars",
            "Big Thunder Mountain",
            "Phantom Manor",
            "Pirates of the Caribbean",
            "Indiana Jones™ and the Temple of Peril",
            "Peter Pan's Flight",
            "\"it's a small world\"",
            "Star Wars Hyperspace Mountain",
            "Buzz Lightyear Laser Blast",
            "Orbitron®",
        ],
    },
    "route_hora_invalida.json": {
        "fecha": "2026-11-01",
        "hora_inicio": "05:00",
        "seleccion_nombres": [
            "Horse-Drawn Streetcars",
            "Big Thunder Mountain",
            "Pirates of the Caribbean",
        ],
    },
}


def escribir(nombre_archivo, contenido, directorio=OUT_DIR):
    ruta = os.path.join(directorio, nombre_archivo)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(contenido, f, ensure_ascii=False, indent=2)
    return ruta


def exportar_park():
    park = json.loads(json.dumps(construir_park()))  # copia, para no tocar la caché
    for nodo in park["nodos"]:
        nodo.pop("tipo", None)
    escribir("park.json", park)
    print(
        f"park.json: {len(park['nodos'])} nodos, {len(park['aristas'])} aristas, "
        f"{len(park['fechas'])} fechas"
    )


def exportar_rutas():
    park = construir_park()
    id_por_nombre = {n["nombre"]: n["id"] for n in park["nodos"]}

    for archivo, cfg in ESCENARIOS.items():
        seleccion = [id_por_nombre[nombre] for nombre in cfg["seleccion_nombres"]]
        respuesta = dataclasses.asdict(
            planificar(cfg["fecha"], cfg["hora_inicio"], seleccion)
        )
        respuesta["_request"] = {
            "fecha": cfg["fecha"],
            "hora_inicio": cfg["hora_inicio"],
            "seleccion": seleccion,
        }
        escribir(archivo, respuesta)
        print(
            f"{archivo}: estado={respuesta['estado']} pasos={len(respuesta['itinerario'])} "
            f"descartadas={len(respuesta['descartadas'])} "
            f"resoluciones_milp={respuesta['resoluciones_milp']}"
        )


def _resumen(nombre, respuesta):
    print(
        f"{nombre}: estado={respuesta['estado']} metodo={respuesta['metodo']} "
        f"puntaje={respuesta['puntaje_total']} visitadas={respuesta['n_visitadas']}"
    )


def exportar_op():
    from fastapi.testclient import TestClient

    os.makedirs(OUT_DIR_OP, exist_ok=True)
    cliente = TestClient(app)

    cfg = ESCENARIO_PRECALCULADO
    guardada = planificar_op(cfg["fecha"], cfg["clave"], perfil="por_defecto", time_limit=None)
    respuesta = respuesta_precalculada(guardada, cfg["hora_inicio"], cfg["clave"], 0.0)
    respuesta["calculo_ms"] = 0
    respuesta["_request"] = {"fecha": cfg["fecha"], "hora_inicio": cfg["hora_inicio"]}
    escribir("route_ok_precalculado.json", respuesta, OUT_DIR_OP)
    _resumen("op/route_ok_precalculado.json", respuesta)

    for archivo, peticion in ESCENARIOS_OP.items():
        r = cliente.post("/api/route", json=peticion)
        r.raise_for_status()
        respuesta = r.json()
        respuesta["_request"] = peticion
        escribir(archivo, respuesta, OUT_DIR_OP)
        _resumen(f"op/{archivo}", respuesta)

    escribir("perfiles.json", cliente.get("/api/perfiles").json(), OUT_DIR_OP)
    print(f"op/perfiles.json · time_limit en vivo = {config.OP_TIME_LIMIT_S:g} s")


def main_export():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Falla temprano si la BD no responde.
    with datos.cursor() as cur:
        cur.execute("SELECT 1")
    exportar_park()
    exportar_op()


if __name__ == "__main__":
    main_export()
