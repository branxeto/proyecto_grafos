"""Pruebas de api/formulaciones.py (experimento F0–F3 del OP libre).

1. F0 ≡ resolver_op: matrices c, cotas, integralidad, A, lhs y rhs idénticas
   (np.array_equal) en 3 instancias. Se espía `milp` en ambos módulos y no se resuelve nada.
2. F1, F2 y F3 contra fuerza bruta: en subinstancias de 8 candidatas y 10 valores de T_max,
   n_visitadas == óptimo de Held-Karp sobre caminos abiertos desde la entrada, y la ruta
   devuelta es factible (sin subtours, Σt ≤ T_max, coherencia horaria).
3. Una instancia real completa: F1–F3 visitan lo mismo que resolver_op.

Necesitan el contenedor PostgreSQL arriba (solo lectura).
"""
import functools
import math
import random

import numpy as np
import pytest

from api import datos, optimizador
from api import formulaciones as F
from api.candidatas import candidatas_op_fecha
from api.config import DURACION_ESTANDAR_JUEGO
from api.optimizador import DUMMY_SINK, construir_instancia, reconstruir_itinerario, resolver_op


# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def _conexiones():
    return tuple(datos.cargar_conexiones())


@functools.lru_cache(maxsize=None)
def _fecha(fecha):
    rows = datos.cargar_atracciones(fecha)
    ids, _excluidas = candidatas_op_fecha(fecha)
    return rows, tuple(ids)


def instancia(fecha, k=None, semilla=None):
    """Instancia del OP libre de `fecha`; con `k`, k candidatas al azar (orden original)."""
    rows, ids = _fecha(fecha)
    if k is not None:
        elegidas = set(random.Random(semilla).sample(ids, k))
        ids = tuple(i for i in ids if i in elegidas)
    return construir_instancia(rows, list(_conexiones()), candidatos=list(ids), prioritarias=())


# ---------------------------------------------------------------------------
# 1. F0 ≡ resolver_op
# ---------------------------------------------------------------------------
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


@pytest.mark.parametrize(
    "fecha,t_max,k,semilla",
    [
        ("2026-11-01", 270, None, None),
        ("2026-11-03", 60, None, None),
        ("2026-11-04", 150, 12, 7),
    ],
)
def test_f0_matrices_identicas_a_resolver_op(monkeypatch, fecha, t_max, k, semilla):
    inst = instancia(fecha, k, semilla)
    espia_ref = _EspiaMilp()
    espia_f0 = _EspiaMilp()
    monkeypatch.setattr(optimizador, "milp", espia_ref)
    monkeypatch.setattr(F, "milp", espia_f0)

    resolver_op(inst, t_max)
    F.resolver_op_variante(inst, t_max, "F0")

    assert len(espia_ref.llamadas) == 1 and len(espia_f0.llamadas) == 1
    ref, f0 = espia_ref.llamadas[0], espia_f0.llamadas[0]
    for clave in ("c", "integrality", "lb", "ub", "A", "A_lb", "A_ub"):
        assert ref[clave].shape == f0[clave].shape, f"forma distinta en {clave}"
        assert np.array_equal(ref[clave], f0[clave]), f"valores distintos en {clave}"


# ---------------------------------------------------------------------------
# 2. F1–F3 contra Held-Karp
# ---------------------------------------------------------------------------
def held_karp(inst):
    """Costo mínimo de un camino abierto desde la entrada que visita exactamente k
    candidatas, para cada k (índice 0..n). Costos t[e,j] y t[i,j] de la instancia."""
    e = inst.id_entrada
    nodos = inst.juegos_candidatos
    n = len(nodos)
    INF = math.inf
    costo = [[inst.t.get((a, b), INF) for b in nodos] for a in nodos]

    dp = [[INF] * n for _ in range(1 << n)]
    for j, nodo in enumerate(nodos):
        dp[1 << j][j] = inst.t[e, nodo]
    for mask in range(1, 1 << n):
        for ultimo in range(n):
            actual = dp[mask][ultimo]
            if actual == INF:
                continue
            for j in range(n):
                if mask & (1 << j):
                    continue
                nuevo = actual + costo[ultimo][j]
                siguiente = mask | (1 << j)
                if nuevo < dp[siguiente][j]:
                    dp[siguiente][j] = nuevo

    minimo_por_k = [0.0] + [INF] * n
    for mask in range(1, 1 << n):
        k = bin(mask).count("1")
        minimo_por_k[k] = min(minimo_por_k[k], min(dp[mask]))
    return minimo_por_k


def optimo_hk(minimo_por_k, t_max):
    k = max(k for k, costo in enumerate(minimo_por_k) if costo <= t_max)
    return k, minimo_por_k[k]


def verificar_ruta(inst, r, t_max):
    """Ruta factible y coherente; devuelve su tiempo total."""
    e = inst.id_entrada
    pasos = reconstruir_itinerario(inst, r.sol)
    ids = [p["id"] for p in pasos]

    # Sin subtours: los nodos con y = 1 son exactamente los del camino desde la entrada.
    assert len(ids) == len(set(ids)) == r.total_juegos
    visitados = {j for j, k in r.modelo.idx_y.items() if r.res.x[k] > 0.5}
    assert visitados == set(ids)
    idx = {a: k for k, a in enumerate(inst.arcos_validos)}
    activos = {a for a in inst.arcos_validos if r.sol[idx[a]] > 0.5}
    assert activos == set(zip([e] + ids, ids)) | {(ids[-1], DUMMY_SINK)}

    # Coherencia horaria
    anterior, acumulado = e, 0
    for p in pasos:
        assert p["desde_id"] == anterior
        assert p["caminata_min"] == inst.dist_caminata[anterior][p["id"]]
        assert p["espera_min"] == inst.tiempos_espera.get(p["id"], 0)
        assert p["duracion_min"] == DURACION_ESTANDAR_JUEGO
        acumulado += p["caminata_min"] + p["espera_min"] + p["duracion_min"]
        assert p["acumulado_min"] == acumulado
        anterior = p["id"]

    total = sum(inst.t[a] for a in activos)
    assert math.isclose(total, pasos[-1]["acumulado_min"])
    assert total <= t_max + 1e-9
    return total


SUBINSTANCIAS = [("2026-11-02", 11), ("2026-11-05", 23)]


@pytest.mark.parametrize("variante", ["F1", "F2", "F3"])
@pytest.mark.parametrize("fecha,semilla", SUBINSTANCIAS)
def test_variante_igual_a_held_karp(fecha, semilla, variante):
    inst = instancia(fecha, 8, semilla)
    assert len(inst.juegos_candidatos) == 8
    minimo_por_k = held_karp(inst)
    t_min = math.ceil(min(inst.t[inst.id_entrada, j] for j in inst.juegos_candidatos))
    t_max_todo = math.ceil(minimo_por_k[8]) + 5
    valores = sorted({int(round(v)) for v in np.linspace(t_min, t_max_todo, 10)})
    assert len(valores) == 10

    hubo_poda = False
    for t_max in valores:
        k_opt, costo_opt = optimo_hk(minimo_por_k, t_max)
        r = F.resolver_op_variante(inst, t_max, variante)

        assert r.success, f"T_max={t_max}: {r.res.message}"
        assert r.total_juegos == k_opt, f"T_max={t_max}: {r.total_juegos} ≠ HK {k_opt}"
        total = verificar_ruta(inst, r, t_max)
        assert total <= costo_opt + F.tolerancia_min(r.res.fun, t_max) + 1e-9
        hubo_poda |= r.modelo.nodos_quitados > 0 or r.modelo.arcos_quitados > 0

    assert hubo_poda, "el barrido no ejercitó el preprocesamiento"


# ---------------------------------------------------------------------------
# 3. Instancia real completa
# ---------------------------------------------------------------------------
def test_instancia_real_igual_a_resolver_op():
    inst = instancia("2026-11-03")
    t_max = 60
    ref = resolver_op(inst, t_max)
    assert ref.success
    for variante in ("F1", "F2", "F3"):
        r = F.resolver_op_variante(inst, t_max, variante)
        assert r.success, variante
        assert r.total_juegos == ref.total_juegos, variante
        verificar_ruta(inst, r, t_max)
