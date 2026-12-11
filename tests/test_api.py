"""Pruebas de la API HTTP.

Comprueban el contrato de GET /api/park (37 nodos, 39 aristas, 5 fechas, tipos y encuadre),
que su contenido coincide nodo a nodo con data/mock/park.json salvo el campo `tipo` (que es
nuevo), /api/health, GET /api/perfiles y POST /api/route del OP con puntajes (Fase 3a):
precálculo con redondeo hacia arriba, caché, 422 y 429, y los mocks de data/mock/op/.
"""
import json
import os

import pytest
from fastapi.testclient import TestClient

from api import app as app_mod
from api import config, perfiles
from api import planificador as P
from api.app import app, construir_park

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCKS = os.path.join(RAIZ, "data", "mock")
MOCKS_OP = os.path.join(MOCKS, "op")

ZONAS = {"Main Street U.S.A.", "Frontierland", "Adventureland", "Fantasyland", "Discoveryland"}


@pytest.fixture(scope="module")
def cliente():
    return TestClient(app)


def mock(nombre):
    with open(os.path.join(MOCKS, nombre), encoding="utf-8") as f:
        return json.load(f)


def test_health(cliente):
    r = cliente.get("/api/health")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["ok"] is True
    assert cuerpo["db"].startswith("PostgreSQL 16."), cuerpo["db"]
    print(cuerpo)


def test_park_cumple_el_contrato(cliente):
    r = cliente.get("/api/park")
    assert r.status_code == 200
    park = r.json()

    assert park["parque"]["entrada_id"] == config.ID_ENTRADA
    assert len(park["nodos"]) == 37
    assert len(park["aristas"]) == 39
    assert len(park["fechas"]) == 5
    assert [f["fecha"] for f in park["fechas"]] == sorted(config.HORARIOS)
    for f in park["fechas"]:
        assert (f["apertura"], f["cierre"]) == config.HORARIOS[f["fecha"]]

    ids = {n["id"] for n in park["nodos"]}
    assert len(ids) == 37
    assert sum(n["es_entrada"] for n in park["nodos"]) == 1

    for n in park["nodos"]:
        assert n["zona"] in ZONAS
        assert 0.0 <= n["x"] <= 1.0 and 0.0 <= n["y"] <= 1.0
        assert round(n["x"], 4) == n["x"] and round(n["y"], 4) == n["y"]
        assert set(n["esperas"]) <= set(config.HORARIOS)
        assert n["sin_dato_espera"] == (len(n["esperas"]) == 0)
        esperado = (
            "entrada"
            if n["es_entrada"]
            else "estacion"
            if "Disneyland Railroad" in n["nombre"]
            else "atraccion"
        )
        assert n["tipo"] == esperado, n["nombre"]

    # Las aristas son únicas, no dirigidas y entre nodos declarados.
    vistas = set()
    for a in park["aristas"]:
        assert a["a"] in ids and a["b"] in ids
        clave = tuple(sorted((a["a"], a["b"])))
        assert clave not in vistas
        vistas.add(clave)
        assert a["minutos"] >= 0

    tipos = {}
    for n in park["nodos"]:
        tipos[n["tipo"]] = tipos.get(n["tipo"], 0) + 1
    print(f"nodos={len(park['nodos'])} aristas={len(park['aristas'])} fechas={len(park['fechas'])} tipos={tipos}")


def test_park_coincide_con_el_mock(cliente):
    obtenido = cliente.get("/api/park").json()
    esperado = mock("park.json")

    assert obtenido["parque"] == esperado["parque"]
    assert obtenido["fechas"] == esperado["fechas"]
    assert obtenido["aristas"] == esperado["aristas"]
    assert [n["id"] for n in obtenido["nodos"]] == [n["id"] for n in esperado["nodos"]]

    diferencias = []
    for actual, previo in zip(obtenido["nodos"], esperado["nodos"]):
        assert set(actual) - set(previo) == {"tipo"}, "campos nuevos inesperados"
        for campo, valor in previo.items():
            if actual[campo] != valor:
                diferencias.append((previo["nombre"], campo, valor, actual[campo]))

    if diferencias:
        for nombre, campo, antes, ahora in diferencias:
            print(f"DIFERENCIA {nombre}.{campo}: mock={antes!r} api={ahora!r}")
    assert not diferencias, f"{len(diferencias)} diferencias con data/mock/park.json"
    print("37 nodos idénticos al mock salvo el campo nuevo 'tipo'")


def test_park_se_cachea():
    construir_park.cache_clear()
    primero = construir_park()
    segundo = construir_park()
    assert primero is segundo
    assert construir_park.cache_info().hits >= 1


# ---------------------------------------------------------------------------
# POST /api/route y GET /api/perfiles (Fase 3a)
# ---------------------------------------------------------------------------
BIG_THUNDER = "852d957c-382e-4afb-bb74-70c9a79055df"
RUTA_LIGERA = {"fecha": "2026-11-02", "hora_inicio": "20:30", "perfil": "joven"}


def mock_op(nombre):
    with open(os.path.join(MOCKS_OP, nombre), encoding="utf-8") as f:
        return json.load(f)


def limpiar_estado():
    app_mod.cargar_precalculo.cache_clear()
    app_mod.CACHE_RUTAS.limpiar()
    app_mod.LIMITADOR.reiniciar()


@pytest.fixture(autouse=True)
def estado_limpio(monkeypatch, tmp_path):
    """Precálculo vacío (aunque exista data/precalculo), caché y limitador reiniciados."""
    monkeypatch.setattr(config, "DIR_PRECALCULO", str(tmp_path / "sin_precalculo"))
    limpiar_estado()
    yield
    limpiar_estado()


def respuesta_rapida(fecha, hora, puntajes=None, perfil=None, time_limit=None):
    """planificar_op falso (sin BD ni solver) con una respuesta válida del contrato."""
    return P._respuesta_op("sin_tiempo", "falsa", fecha, hora, perfil, 0.0, 1)


def escribir_precalculo(directorio, fecha, resultados):
    os.makedirs(directorio, exist_ok=True)
    with open(os.path.join(directorio, f"op_por_defecto_{fecha}.json"), "w",
              encoding="utf-8") as f:
        json.dump({"version": 1, "generado": "2026-12-11T00:00:00", "paso_min": 5,
                   "resultados": resultados}, f)


def test_perfiles_contrato(cliente):
    r = cliente.get("/api/perfiles")
    assert r.status_code == 200
    cuerpo = r.json()
    assert [p["id"] for p in cuerpo["perfiles"]] == list(perfiles.PERFILES)
    assert cuerpo["categorias"] == perfiles.CATEGORIAS
    assert len(cuerpo["categorias"]) == 32
    for perfil, puntajes in cuerpo["puntajes"].items():
        assert puntajes == perfiles.puntajes_base(perfil)
    assert set(cuerpo["puntajes"]["por_defecto"].values()) == {5}
    assert cuerpo == mock_op("perfiles.json")


def test_route_lee_el_precalculo_y_redondea_hacia_arriba(cliente, monkeypatch, tmp_path):
    guardada = mock_op("route_ok_precalculado.json")
    guardada.pop("_request")
    guardada.update(hora_inicio="12:35", metodo="milp", mensaje="Ruta óptima de prueba.")
    directorio = str(tmp_path / "precalculo")
    escribir_precalculo(directorio, "2026-11-02", {"12:35": guardada, "09:30": guardada})
    monkeypatch.setattr(config, "DIR_PRECALCULO", directorio)
    llamadas = []

    def en_vivo(*a, **k):
        llamadas.append(a[:2])
        return respuesta_rapida(*a, **k)

    monkeypatch.setattr(P, "planificar_op", en_vivo)

    for hora, perfil in [("12:32", None), ("12:31", "por_defecto"), ("12:35", None)]:
        cuerpo = {"fecha": "2026-11-02", "hora_inicio": hora}
        if perfil:
            cuerpo["perfil"] = perfil
        r = cliente.post("/api/route", json=cuerpo)
        assert r.status_code == 200
        obtenido = r.json()
        assert obtenido["metodo"] == "precalculado"
        assert obtenido["hora_inicio"] == "12:35"
        assert obtenido["puntaje_total"] == guardada["puntaje_total"]
        assert [p["id"] for p in obtenido["itinerario"]] == [p["id"] for p in guardada["itinerario"]]
        redondeo = f"redondeada hacia arriba de {hora} a 12:35"
        assert (redondeo in obtenido["mensaje"]) == (hora != "12:35"), obtenido["mensaje"]
        print(f"{hora} → {obtenido['hora_inicio']}: {obtenido['mensaje']}")
    assert llamadas == []

    # Sin clave (12:36 → 12:40), con puntajes, con otro perfil o redondeo al cierre: en vivo.
    for extra in [{"hora_inicio": "12:36"}, {"puntajes": {BIG_THUNDER: 5}},
                  {"perfil": "joven"}, {"hora_inicio": "20:57"}]:
        cuerpo = {"fecha": "2026-11-02", "hora_inicio": "12:32", **extra}
        r = cliente.post("/api/route", json=cuerpo)
        assert r.status_code == 200 and r.json()["metodo"] != "precalculado", extra
    assert len(llamadas) == 4


def test_route_no_usa_el_precalculo_fuera_de_horario(cliente, monkeypatch, tmp_path):
    guardada = mock_op("route_ok_precalculado.json")
    directorio = str(tmp_path / "precalculo")
    escribir_precalculo(directorio, "2026-11-02", {"09:30": guardada})
    monkeypatch.setattr(config, "DIR_PRECALCULO", directorio)
    # 09:28 redondearía a 09:30, pero es antes de la apertura: hora_invalida.
    r = cliente.post("/api/route", json={"fecha": "2026-11-02", "hora_inicio": "09:28"})
    assert r.status_code == 200
    assert r.json()["estado"] == "hora_invalida"


def test_route_422(cliente, monkeypatch):
    def falla(*_a, **_k):
        raise AssertionError("no debía calcularse nada")

    monkeypatch.setattr(P, "planificar_op", falla)
    base = {"fecha": "2026-11-02", "hora_inicio": "10:00"}
    casos = {
        "seleccion": {**base, "seleccion": [BIG_THUNDER]},
        "seleccion vacía": {**base, "seleccion": []},
        "fecha sin horario": {**base, "fecha": "2026-11-06"},
        "falta hora_inicio": {"fecha": "2026-11-02"},
        "hora mal formada": {**base, "hora_inicio": "25:00"},
        "perfil desconocido": {**base, "perfil": "jubilado"},
        "id desconocido": {**base, "puntajes": {"no-existe": 5}},
        "entrada como id": {**base, "puntajes": {config.ID_ENTRADA: 5}},
        "11": {**base, "puntajes": {BIG_THUNDER: 11}},
        "-1": {**base, "puntajes": {BIG_THUNDER: -1}},
        "2.5": {**base, "puntajes": {BIG_THUNDER: 2.5}},
        "True": {**base, "puntajes": {BIG_THUNDER: True}},
        "texto": {**base, "puntajes": {BIG_THUNDER: "5"}},
    }
    for etiqueta, cuerpo in casos.items():
        r = cliente.post("/api/route", json=cuerpo)
        assert r.status_code == 422, etiqueta
        print(f"{etiqueta}: 422 {str(r.json()['detail'])[:90]}")
    r = cliente.post("/api/route", json=casos["seleccion"])
    assert r.json()["detail"] == "La selección manual fue reemplazada por puntajes."


def test_route_cachea(cliente, monkeypatch):
    llamadas = []
    real = P.resolver_op_variante

    def contador(*a, **k):
        llamadas.append(1)
        return real(*a, **k)

    monkeypatch.setattr(P, "resolver_op_variante", contador)
    primera = cliente.post("/api/route", json=RUTA_LIGERA).json()
    segunda = cliente.post("/api/route", json=RUTA_LIGERA).json()
    assert len(llamadas) == 1
    primera.pop("calculo_ms"), segunda.pop("calculo_ms")
    assert primera == segunda and primera["metodo"] == "milp"

    # Mismos puntajes efectivos con otro "perfil": misma entrada de caché, perfil propio.
    tercera = cliente.post("/api/route", json={
        "fecha": "2026-11-02", "hora_inicio": "20:30",
        "puntajes": perfiles.puntajes_base("joven"),
    }).json()
    assert len(llamadas) == 1
    assert tercera["perfil"] == "por_defecto"
    assert tercera["itinerario"] == primera["itinerario"]


def test_route_429_concurrente(cliente, monkeypatch):
    monkeypatch.setattr(P, "planificar_op", respuesta_rapida)
    app_mod.LIMITADOR.en_curso["testclient"] = 1  # un cálculo en curso desde esta IP
    r = cliente.post("/api/route", json=RUTA_LIGERA)
    assert r.status_code == 429
    print(r.json()["detail"])
    # Otra IP no se ve afectada; al terminar el cálculo en curso se libera.
    otra = cliente.post("/api/route", json=RUTA_LIGERA, headers={"X-Forwarded-For": "10.0.0.9"})
    assert otra.status_code == 200
    app_mod.LIMITADOR.salir("testclient")
    app_mod.CACHE_RUTAS.limpiar()
    assert cliente.post("/api/route", json=RUTA_LIGERA).status_code == 200


def test_route_429_por_hora(cliente, monkeypatch):
    monkeypatch.setattr(app_mod, "LIMITE_POR_HORA", 2)
    monkeypatch.setattr(P, "planificar_op", respuesta_rapida)

    def pedir(hora, **kw):
        cuerpo = {"fecha": "2026-11-02", "hora_inicio": hora, "perfil": "joven"}
        return cliente.post("/api/route", json=cuerpo, **kw).status_code

    assert [pedir("15:00"), pedir("15:05"), pedir("15:10")] == [200, 200, 429]
    assert pedir("15:00") == 200  # caché: no cuenta
    assert pedir("08:00") == 200  # fuera de horario: no calcula, no cuenta
    assert pedir("15:10", headers={"X-Forwarded-For": "10.0.0.7, 172.16.0.1"}) == 200


@pytest.mark.parametrize(
    "archivo",
    ["route_ok_precalculado.json", "route_ok_vivo.json", "route_sin_tiempo.json",
     "route_hora_invalida.json"],
)
def test_route_reproduce_los_mocks_op(cliente, archivo):
    esperado = mock_op(archivo)
    peticion = dict(esperado["_request"])
    if esperado["metodo"] == "precalculado":
        # Sin precálculo en el test: se recalcula en vivo desde la hora ya redondeada.
        assert "redondeada hacia arriba" in esperado["mensaje"]
        assert peticion["hora_inicio"] != esperado["hora_inicio"]
        peticion["hora_inicio"] = esperado["hora_inicio"]
    r = cliente.post("/api/route", json=peticion)
    assert r.status_code == 200
    obtenido = r.json()

    for campo in ("estado", "fecha", "hora_inicio", "perfil", "t_max_min", "tiempo_total_min",
                  "puntaje_total", "n_candidatas", "n_visitadas", "optimo_verificado"):
        assert obtenido[campo] == esperado[campo], campo
    if esperado["metodo"] != "precalculado":
        assert obtenido["metodo"] == esperado["metodo"]
    for lista in ("itinerario", "no_incluidas", "excluidas"):
        assert [x["id"] for x in obtenido[lista]] == [x["id"] for x in esperado[lista]], lista
    print(f"{archivo}: estado={obtenido['estado']} metodo={obtenido['metodo']} "
          f"puntaje={obtenido['puntaje_total']} pasos={obtenido['n_visitadas']}")


def test_mocks_del_contrato_viejo_intactos():
    """El frontend usa los mocks viejos hasta la Fase 3b: siguen existiendo con su forma."""
    for archivo in ("route_ok.json", "route_parcial.json", "route_hora_invalida.json"):
        viejo = mock(archivo)
        assert "seleccion" in viejo["_request"] and "descartadas" in viejo, archivo


def test_sin_cors_abierto(cliente):
    r = cliente.get("/api/park", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}
