"""Genera los mocks estáticos del contrato de API en data/mock/, desde la BD y el
planificador real (solo lectura).

- park.json: el contrato de GET /api/park SIN el campo `tipo`. Ese campo es posterior al
  export del diseño, y data/mock/park.json es justamente la entrada que consumió
  design/claude-design-export/; tests/test_api.py comprueba que `tipo` es el único campo
  nuevo que añade la API.
- route_*.json: la respuesta de POST /api/route tal como la produce api.planificador
  (con inicio_juego, salida y sin_dato_espera), conservando "_request" para poder
  reproducir cada escenario.

Uso: .venv/bin/python scripts/exportar_mocks.py
"""
import dataclasses
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import datos  # noqa: E402
from api.app import construir_park  # noqa: E402
from api.planificador import planificar  # noqa: E402

OUT_DIR = "data/mock"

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


def escribir(nombre_archivo, contenido):
    ruta = os.path.join(OUT_DIR, nombre_archivo)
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


def main_export():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Falla temprano si la BD no responde.
    with datos.cursor() as cur:
        cur.execute("SELECT 1")
    exportar_park()
    exportar_rutas()


if __name__ == "__main__":
    main_export()
