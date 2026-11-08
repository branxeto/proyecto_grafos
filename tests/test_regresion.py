"""Pruebas de regresión del refactor de main.py (Fase 1).

Protegen el invariante 1 de CLAUDE.md por dos vías independientes:

1. `test_salida_identica_al_reporte`: ejecuta resolver_recorrido_disney() y compara su
   stdout byte a byte con la sección correspondiente de reports/prueba_main.txt.

   Cómo se extraen las secciones del reporte: el archivo intercala encabezados propios
   ("=== Escenario 1: fecha=2026-11-01, T_max=180 ===") que main.py NO imprime. Se parte el
   texto con re.split sobre ese patrón ancorado a inicio de línea y se descarta el primer
   trozo (vacío). Cada sección resultante empieza ya con la línea en blanco que main.py
   emite como primer carácter (print("\\n=== ITINERARIO ÓPTIMO…")), así que el prefijo se
   compara tal cual. Lo único que se normaliza es el final: entre secciones el reporte
   añadió una línea en blanco de separación, por eso se comparan ambos lados con
   rstrip("\\n").

2. `test_matrices_identicas_al_original`: comprueba que c, A, lhs, rhs, lb, ub e
   integrality que construye api.optimizador.resolver_op son exactamente las del main.py
   original (copia intacta en tests/_main_original.py). Se instrumenta `milp` con un espía
   que no resuelve nada, así que esta prueba es instantánea.

Ambas necesitan el contenedor PostgreSQL arriba (solo lectura).
"""
import contextlib
import difflib
import io
import os
import re

import numpy as np
import pytest

import main
from api import datos, optimizador
from tests import _main_original

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTE = os.path.join(RAIZ, "reports", "prueba_main.txt")

PATRON_ESCENARIO = re.compile(r"^=== Escenario \d+: [^\n]*===\n", re.MULTILINE)

ESCENARIOS = [("2026-11-01", 180), ("2026-11-03", 600)]


def secciones_del_reporte():
    with open(REPORTE, encoding="utf-8") as f:
        texto = f.read()
    partes = PATRON_ESCENARIO.split(texto)
    assert partes[0] == "", "El reporte no empieza con un encabezado de escenario"
    return partes[1:]


def capturar(fecha, t_max, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        main.resolver_recorrido_disney(
            fecha_visita=fecha, tiempo_max_minutos=t_max, **kwargs
        )
    return buf.getvalue()


@pytest.mark.parametrize("indice,fecha,t_max", [(i, f, t) for i, (f, t) in enumerate(ESCENARIOS)])
def test_salida_identica_al_reporte(indice, fecha, t_max):
    esperado = secciones_del_reporte()[indice]
    obtenido = capturar(fecha, t_max)

    assert obtenido.endswith("\n")
    if obtenido.rstrip("\n") != esperado.rstrip("\n"):
        diff = "\n".join(
            difflib.unified_diff(
                esperado.rstrip("\n").splitlines(),
                obtenido.rstrip("\n").splitlines(),
                fromfile="reports/prueba_main.txt",
                tofile="salida actual",
                lineterm="",
            )
        )
        pytest.fail(f"La salida cambió respecto a la línea base:\n{diff}")


class _EspiaMilp:
    """Sustituto de scipy.optimize.milp: guarda los argumentos y no resuelve nada."""

    def __init__(self):
        self.llamadas = []

    def __call__(self, c, integrality, bounds, constraints):
        self.llamadas.append(
            {
                "c": np.asarray(c),
                "integrality": np.asarray(integrality),
                "lb": np.asarray(bounds.lb),
                "ub": np.asarray(bounds.ub),
                "A": np.asarray(constraints.A),
                "A_lb": np.asarray(constraints.lb),
                "A_ub": np.asarray(constraints.ub),
            }
        )
        return _ResultadoFalso()


class _ResultadoFalso:
    success = False
    message = "(espía: no se resolvió)"
    x = None


CASOS_MATRICES = [
    pytest.param({}, id="sin-prioritarias"),
    pytest.param(
        {"perfil_filtro": "__NINGUNO__", "_usar_seleccion": True},
        id="seleccion-como-prioritarias",
    ),
]


@pytest.mark.parametrize("extra", CASOS_MATRICES)
def test_matrices_identicas_al_original(monkeypatch, extra):
    kwargs = dict(extra)
    if kwargs.pop("_usar_seleccion", False):
        # El modo que usará la API: candidatos = selección (prioritarias) y ningún
        # entityType coincide con el perfil, así que el filtro general no aporta nodos.
        rows = datos.cargar_atracciones("2026-11-01")
        ids = [r[0] for r in rows if r[0] != main.ID_ENTRADA][:12]
        kwargs["atracciones_prioritarias"] = ids

    espia_nuevo = _EspiaMilp()
    espia_original = _EspiaMilp()
    monkeypatch.setattr(optimizador, "milp", espia_nuevo)
    monkeypatch.setattr(_main_original, "milp", espia_original)

    capturar("2026-11-01", 180, **kwargs)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _main_original.resolver_recorrido_disney(
            fecha_visita="2026-11-01", tiempo_max_minutos=180, **kwargs
        )

    assert len(espia_nuevo.llamadas) == 1
    assert len(espia_original.llamadas) == 1
    nuevo, original = espia_nuevo.llamadas[0], espia_original.llamadas[0]

    for clave in ("c", "integrality", "lb", "ub", "A", "A_lb", "A_ub"):
        assert nuevo[clave].shape == original[clave].shape, f"forma distinta en {clave}"
        assert np.array_equal(nuevo[clave], original[clave]), f"valores distintos en {clave}"
