"""Pruebas de api/formulaciones.py (experimento F0–F3 del OP libre).

1. F0 ≡ resolver_op: matrices c, cotas, integralidad, A, lhs y rhs idénticas
   (np.array_equal) en 3 instancias. Se espía `milp` en ambos módulos y no se resuelve nada.
2. F1, F2 y F3 contra fuerza bruta: en subinstancias de 8 candidatas y 10 valores de T_max,
   n_visitadas == óptimo de Held-Karp sobre caminos abiertos desde la entrada, y la ruta
   devuelta es factible (sin subtours, Σt ≤ T_max, coherencia horaria).
3. Una instancia real completa: F1–F3 visitan lo mismo que resolver_op.
4. Puntajes P_i ∈ [0, 10]: F0 con P_i = 1 ≡ resolver_op; filtrado de P = 0 ≡
   construir_instancia con esas candidatas; F0–F3 contra Held-Karp que maximiza Σ P_i
   (2 subinstancias × 8 candidatas × 10 T_max × 2 vectores); validación de puntajes.
5. "Nada cabe" → sin_tiempo en las 4 variantes sin llamar al solver; time_limit.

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


CASOS_F0 = [
        ("2026-11-01", 270, None, None),
        ("2026-11-03", 60, None, None),
        ("2026-11-04", 150, 12, 7),
]


@pytest.mark.parametrize("con_unos", [False, True], ids=["sin_puntajes", "puntajes_1"])
@pytest.mark.parametrize("fecha,t_max,k,semilla", CASOS_F0)
def test_f0_matrices_identicas_a_resolver_op(monkeypatch, fecha, t_max, k, semilla, con_unos):
    """F0 sin puntajes, y con P_i = 1 explícito, arma exactamente el modelo de resolver_op."""
    inst = instancia(fecha, k, semilla)
    puntajes = {j: 1 for j in inst.juegos_candidatos} if con_unos else None
    espia_ref = _EspiaMilp()
    espia_f0 = _EspiaMilp()
    monkeypatch.setattr(optimizador, "milp", espia_ref)
    monkeypatch.setattr(F, "milp", espia_f0)

    resolver_op(inst, t_max)
    F.resolver_op_variante(inst, t_max, "F0", puntajes=puntajes)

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


# ---------------------------------------------------------------------------
# 4. Puntajes
# ---------------------------------------------------------------------------
def vector_puntajes(ids, tipo, semilla):
    """A: enteros 0–10; B: 1–10 con el 30 % (redondeado) de los ids en 0."""
    rnd = random.Random(semilla)
    if tipo == "A":
        return {j: rnd.randint(0, 10) for j in ids}
    ceros = set(rnd.sample(list(ids), round(0.3 * len(ids))))
    return {j: 0 if j in ceros else rnd.randint(1, 10) for j in ids}


VECTORES = [("A", 101), ("B", 202)]


def costo_minimo_por_mascara(inst):
    """Costo mínimo de un camino abierto desde la entrada que visita exactamente las
    candidatas de cada máscara (Held-Karp); inf si no hay camino."""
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
                if not mask & (1 << j):
                    nuevo = actual + costo[ultimo][j]
                    if nuevo < dp[mask | (1 << j)][j]:
                        dp[mask | (1 << j)][j] = nuevo
    return [0.0] + [min(dp[mask]) for mask in range(1, 1 << n)]


def optimo_hk_puntaje(inst, costos, puntajes, t_max):
    """(máx Σ P sobre máscaras con costo ≤ T_max, costo mínimo entre ellas, y el máximo nº
    de candidatas de puntaje > 0 que caben). Recorre TODAS las candidatas, incluidas las de
    puntaje 0, así que también comprueba que excluirlas no cambia el óptimo."""
    nodos = inst.juegos_candidatos
    mejor, costo_mejor, k_card = 0, 0.0, 0
    for mask, costo in enumerate(costos):
        if costo > t_max:
            continue
        elegidos = [nodos[i] for i in range(len(nodos)) if mask >> i & 1]
        p = sum(puntajes[j] for j in elegidos)
        if p > mejor or (p == mejor and costo < costo_mejor):
            mejor, costo_mejor = p, costo
        if all(puntajes[j] > 0 for j in elegidos):
            k_card = max(k_card, len(elegidos))
    return mejor, costo_mejor, k_card


@pytest.mark.parametrize("variante", F.VARIANTES)
@pytest.mark.parametrize("fecha,semilla", SUBINSTANCIAS)
def test_puntajes_igual_a_held_karp(fecha, semilla, variante):
    inst = instancia(fecha, 8, semilla)
    assert len(inst.juegos_candidatos) == 8
    costos = costo_minimo_por_mascara(inst)
    e = inst.id_entrada
    hubo_cero = hubo_diferencia = False

    for tipo, semilla_p in VECTORES:
        puntajes = vector_puntajes(inst.juegos_candidatos, tipo, semilla_p)
        positivas = [j for j in inst.juegos_candidatos if puntajes[j] > 0]
        hubo_cero |= len(positivas) < 8
        mascara_pos = sum(1 << i for i, j in enumerate(inst.juegos_candidatos) if puntajes[j] > 0)
        t_min = math.ceil(min(inst.t[e, j] for j in positivas))
        t_max_todo = math.ceil(costos[mascara_pos]) + 5
        valores = sorted({int(round(v)) for v in np.linspace(t_min, t_max_todo, 10)})
        assert len(valores) == 10

        for t_max in valores:
            p_opt, costo_opt, k_card = optimo_hk_puntaje(inst, costos, puntajes, t_max)
            r = F.resolver_op_variante(inst, t_max, variante, puntajes=puntajes)
            caso = f"{tipo} T_max={t_max}"

            assert r.estado == "optimo" and r.optimo_verificado, f"{caso}: {r.estado}"
            assert r.puntaje_total == p_opt, f"{caso}: Σ P = {r.puntaje_total} ≠ HK {p_opt}"
            total = verificar_ruta(inst, r, t_max)
            assert total <= costo_opt + F.tolerancia_min(r.res.fun, t_max) + 1e-9, caso
            hubo_diferencia |= r.total_juegos < k_card

    assert hubo_cero, "ningún vector excluyó candidatas con puntaje 0"
    assert hubo_diferencia, "los puntajes nunca cambiaron la ruta frente a máx-cardinalidad"


def test_filtrar_por_puntaje_igual_a_construir_instancia():
    inst = instancia("2026-11-04")
    puntajes = vector_puntajes(inst.juegos_candidatos, "B", 7)
    filtrada = F.filtrar_por_puntaje(inst, puntajes)
    positivas = [j for j in inst.juegos_candidatos if puntajes[j] > 0]
    assert len(positivas) < len(inst.juegos_candidatos)

    rows, _ids = _fecha("2026-11-04")
    ref = construir_instancia(rows, list(_conexiones()), candidatos=positivas, prioritarias=())
    assert filtrada.juegos_candidatos == ref.juegos_candidatos
    assert filtrada.arcos_validos == ref.arcos_validos
    assert filtrada.t == ref.t


@pytest.mark.parametrize(
    "malo",
    [11, -1, 2.5, True, "3", None],
    ids=["11", "-1", "2.5", "True", "str", "None"],
)
def test_puntajes_invalidos(malo):
    inst = instancia("2026-11-02", 8, 11)
    puntajes = {j: 5 for j in inst.juegos_candidatos}
    puntajes[inst.juegos_candidatos[3]] = malo
    with pytest.raises(ValueError):
        F.resolver_op_variante(inst, 120, "F1", puntajes=puntajes)


def test_puntajes_faltantes():
    inst = instancia("2026-11-02", 8, 11)
    puntajes = {j: 5 for j in inst.juegos_candidatos[1:]}
    with pytest.raises(ValueError):
        F.resolver_op_variante(inst, 120, "F0", puntajes=puntajes)


# ---------------------------------------------------------------------------
# 5. Nada cabe y time_limit
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("variante", F.VARIANTES)
def test_nada_cabe_es_sin_tiempo(monkeypatch, variante):
    inst = instancia("2026-11-02", 8, 11)
    espia = _EspiaMilp()
    monkeypatch.setattr(F, "milp", espia)
    t_max = min(inst.t[inst.id_entrada, j] for j in inst.juegos_candidatos) - 1
    puntajes = vector_puntajes(inst.juegos_candidatos, "A", 101)

    for p in (None, puntajes):
        r = F.resolver_op_variante(inst, t_max, variante, puntajes=p)
        assert r.estado == "sin_tiempo"
        assert not r.success and not r.tiene_solucion and r.sol is None

    ceros = {j: 0 for j in inst.juegos_candidatos}
    assert F.resolver_op_variante(inst, 500, variante, puntajes=ceros).estado == "sin_candidatas"
    assert espia.llamadas == []


def test_time_limit_se_pasa_como_opcion(monkeypatch):
    inst = instancia("2026-11-02", 8, 11)
    opciones = []

    def espia(c, integrality, bounds, constraints, options=None):
        opciones.append(options)
        return _ResultadoFalso()

    monkeypatch.setattr(F, "milp", espia)
    F.resolver_op_variante(inst, 120, "F2", time_limit=4)
    assert opciones == [{"time_limit": 4.0}]


def test_time_limit_corrida_real():
    inst = instancia("2026-11-05", 8, 23)
    puntajes = vector_puntajes(inst.juegos_candidatos, "A", 101)
    r = F.resolver_op_variante(inst, 120, "F1", puntajes=puntajes, time_limit=60)
    assert r.estado == "optimo" and r.optimo_verificado
    assert r.mip_gap is not None and r.mip_gap <= F.MIP_REL_GAP_HIGHS
    assert r.cota_dual is not None and -r.cota_dual >= r.puntaje_total - 0.5
