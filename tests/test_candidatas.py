"""Pruebas de api/candidatas.py (candidatas del OP libre).

La parte pura no usa la BD; el resto necesita el contenedor PostgreSQL arriba (solo
lectura). La comparación de GET /api/park usa la captura /tmp/park_antes.json, tomada antes
de mover `_tipo` de api/app.py a api/candidatas.tipo_nodo.
"""
import json
import os

import pytest
from fastapi.testclient import TestClient

from api import config, datos
from api.app import app, construir_park
from api.candidatas import candidatas_op, candidatas_op_fecha, tipo_nodo
from api.config import ID_ENTRADA

PARK_ANTES = "/tmp/park_antes.json"
FECHAS = sorted(config.HORARIOS)


def es_subsecuencia(sub, seq):
    it = iter(seq)
    return all(x in it for x in sub)


def nombre_a_id(rows):
    return {nombre: id_ for id_, nombre, _tipo, _espera in rows}


# ---------------------------------------------------------------------------
# Pura (sin BD)
# ---------------------------------------------------------------------------
def test_tipo_nodo():
    assert tipo_nodo(ID_ENTRADA, "Disneyland Railroad Main Street Station") == "entrada"
    assert tipo_nodo("otro-id", "Disneyland Railroad Main Street Station") == "estacion"
    assert tipo_nodo("x", "Disneyland Railroad Frontierland Depot") == "estacion"
    assert tipo_nodo("y", "Phantom Manor") == "atraccion"


def test_candidatas_op_pura_filtra_sin_reordenar():
    rows = [
        ("z", "Zeta", "ATTRACTION", 10),
        ("est", "Disneyland Railroad Fantasyland Station", "ATTRACTION", 0),
        ("a", "Alfa", "ATTRACTION", 0),
        (ID_ENTRADA, "Disneyland Railroad Main Street Station", "ATTRACTION", 0),
        ("sin", "Sin dato", "ATTRACTION", 0),
        ("m", "Eme", "ATTRACTION", 25),
    ]
    con_espera = {"z", "a", "m", "est", ID_ENTRADA}

    ids, excluidas = candidatas_op(rows, con_espera)

    assert ids == ["z", "a", "m"]
    assert excluidas == [
        {"id": "est", "nombre": "Disneyland Railroad Fantasyland Station", "motivo": "estacion"},
        {"id": ID_ENTRADA, "nombre": "Disneyland Railroad Main Street Station", "motivo": "estacion"},
        {"id": "sin", "nombre": "Sin dato", "motivo": "sin_dato_espera"},
    ]
    # Mismo filtro sobre las filas invertidas: el orden sigue al de las filas.
    ids_inv, _ = candidatas_op(rows[::-1], con_espera)
    assert ids_inv == ["m", "a", "z"]


# ---------------------------------------------------------------------------
# Con BD
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("fecha", FECHAS)
def test_candidatas_por_fecha(fecha):
    rows = datos.cargar_atracciones(fecha)
    ids, excluidas = candidatas_op_fecha(fecha)
    nombres = {id_: nombre for id_, nombre, _t, _e in rows}
    por_nombre = nombre_a_id(rows)
    excluidas_ids = {e["id"] for e in excluidas}

    # Ninguna estación ni la entrada; partición exacta de las filas.
    assert ID_ENTRADA not in ids
    assert all(tipo_nodo(i, nombres[i]) == "atraccion" for i in ids)
    assert set(ids).isdisjoint(excluidas_ids)
    assert len(ids) + len(excluidas) == len(rows)

    # Se conserva el orden relativo de las filas.
    assert es_subsecuencia(ids, [r[0] for r in rows])
    assert es_subsecuencia([e["id"] for e in excluidas], [r[0] for r in rows])

    # Exclusiones conocidas de los datos.
    assert por_nombre["Disneyland Railroad Frontierland Depot"] in excluidas_ids
    assert por_nombre["Pirate Galleon"] in excluidas_ids
    pinocchio = por_nombre["Les Voyages de Pinocchio"]
    if fecha == "2026-11-01":
        assert pinocchio in ids
    else:
        assert {"id": pinocchio, "nombre": "Les Voyages de Pinocchio",
                "motivo": "sin_dato_espera"} in excluidas


def test_park_identico_a_la_captura():
    if not os.path.exists(PARK_ANTES):
        pytest.skip(f"falta la captura de referencia {PARK_ANTES}")
    with open(PARK_ANTES, encoding="utf-8") as f:
        antes = json.load(f)
    construir_park.cache_clear()
    r = TestClient(app).get("/api/park")
    assert r.status_code == 200
    assert r.json() == antes
