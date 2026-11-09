"""Pruebas de la API HTTP (Fase 3).

Comprueban el contrato de GET /api/park (37 nodos, 39 aristas, 5 fechas, tipos y encuadre),
que su contenido coincide nodo a nodo con data/mock/park.json salvo el campo `tipo` (que es
nuevo), y el comportamiento de /api/health y /api/route (incluido el 422).
"""
import json
import os

import pytest
from fastapi.testclient import TestClient

from api import config
from api.app import app, construir_park

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCKS = os.path.join(RAIZ, "data", "mock")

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


@pytest.mark.parametrize("archivo", ["route_ok.json", "route_parcial.json", "route_hora_invalida.json"])
def test_route_reproduce_los_mocks(cliente, archivo):
    esperado = mock(archivo)
    r = cliente.post("/api/route", json=esperado["_request"])
    assert r.status_code == 200
    obtenido = r.json()

    assert obtenido["estado"] == esperado["estado"]
    assert obtenido["t_max_min"] == esperado["t_max_min"]
    assert obtenido["tiempo_total_min"] == esperado["tiempo_total_min"]
    assert [p["id"] for p in obtenido["itinerario"]] == [p["id"] for p in esperado["itinerario"]]
    assert [d["id"] for d in obtenido["descartadas"]] == [d["id"] for d in esperado["descartadas"]]
    print(
        f"{archivo}: estado={obtenido['estado']} total={obtenido['tiempo_total_min']} "
        f"pasos={len(obtenido['itinerario'])} descartadas={len(obtenido['descartadas'])}"
    )


def test_route_422(cliente):
    casos = {
        "fecha sin horario": {"fecha": "2026-11-06", "hora_inicio": "10:00", "seleccion": ["x"]},
        "selección vacía": {"fecha": "2026-11-02", "hora_inicio": "10:00", "seleccion": []},
        "falta hora_inicio": {"fecha": "2026-11-02", "seleccion": ["x"]},
        "id desconocido": {"fecha": "2026-11-02", "hora_inicio": "10:00", "seleccion": ["no-existe"]},
    }
    for etiqueta, cuerpo in casos.items():
        r = cliente.post("/api/route", json=cuerpo)
        assert r.status_code == 422, etiqueta
        print(f"{etiqueta}: 422 {str(r.json()['detail'])[:90]}")


def test_sin_cors_abierto(cliente):
    r = cliente.get("/api/park", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}
