"""Pruebas de scripts/comparar_voraz.py: el OP óptimo (F0 sin límite) nunca puntúa menos que
la estrategia voraz (api.heuristica.voraz_razon), porque la ruta voraz es factible para F0.

- Rápidas: 2 escenarios baratos + estructura de la grilla.
- `perf`: los 60 escenarios del reporte (5 fechas × 4 horas × 3 perfiles). Requiere la BD.
"""
import pytest

from scripts import comparar_voraz as cv

RAPIDOS = [("2026-11-02", "12:30", "joven"), ("2026-11-04", "19:00", "grupo_familiar")]


def test_grilla_de_escenarios():
    lista = cv.escenarios()
    assert len(lista) == 5 * 4 * 3
    assert {h for _f, h, _p in lista} == {"09:30", "12:30", "16:00", "19:00"}
    assert {p for _f, _h, p in lista} == {"por_defecto", "joven", "grupo_familiar"}


def _verificar(fila):
    assert fila["estado_op"] == "ok"
    assert fila["metodo_op"] == "milp"  # sin límite ⇒ óptimo verificado
    assert fila["puntaje_op"] >= fila["puntaje_voraz"]
    assert fila["minutos_op"] <= fila["t_max"]
    assert fila["minutos_voraz"] <= fila["t_max"]


@pytest.mark.parametrize("escenario", RAPIDOS, ids=lambda e: " ".join(e))
def test_op_no_peor_que_voraz_rapido(escenario):
    _verificar(cv.comparar(escenario))


@pytest.mark.perf
@pytest.mark.parametrize("escenario", cv.escenarios(), ids=lambda e: " ".join(e))
def test_op_no_peor_que_voraz_todos(escenario):
    _verificar(cv.comparar(escenario))
