"""Pruebas del OP con puntajes (Fase 3a): api/perfiles.py, api/heuristica.py y
api/planificador.planificar_op. Necesitan el contenedor PostgreSQL arriba (solo lectura).

- Estados sin solver (hora_invalida, sin_tiempo) con un resolver_op_variante que falla si
  se llama; sin_candidatas.
- Puntajes: 0 excluye, por defecto 5, perfil + puntajes sobrescriben, validaciones.
- Optimalidad: subinstancias de 8 candidatas (el resto con puntaje 0) contra Held-Karp
  (reutiliza tests/test_formulaciones.py); la voraz es factible y no supera el óptimo.
- time_limit: "límite con solución" → milp_limite con brecha ≥ 0; "límite sin solución"
  → voraz.
- Coherencia horaria y partición visitadas / no_incluidas.
"""
import dataclasses
import functools
import math
import random
from types import SimpleNamespace

import pytest

from api import datos, perfiles
from api import formulaciones as F
from api import planificador as P
from api.candidatas import candidatas_op_fecha
from api.config import DURACION_ESTANDAR_JUEGO, HORARIOS, ID_ENTRADA
from api.heuristica import voraz_razon
from api.optimizador import construir_instancia
from tests.test_formulaciones import costo_minimo_por_mascara, optimo_hk_puntaje

FECHAS = sorted(HORARIOS)
BIG_THUNDER = "852d957c-382e-4afb-bb74-70c9a79055df"
HYPERSPACE = "ddca340c-7ba1-4f23-89eb-0d3d52c84bda"


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def _conexiones():
    return tuple(datos.cargar_conexiones())


@functools.lru_cache(maxsize=None)
def _fecha(fecha):
    rows = datos.cargar_atracciones(fecha)
    ids, _excluidas = candidatas_op_fecha(fecha)
    return rows, tuple(ids)


def sub_puntajes(fecha, k, semilla):
    """k candidatas al azar con puntajes 1–10 y TODAS las demás (de las 32) en 0."""
    _rows, ids = _fecha(fecha)
    rnd = random.Random(semilla)
    muestra = set(rnd.sample(ids, k))
    elegidas = [i for i in ids if i in muestra]
    puntajes = {i: 0 for i in perfiles.CATEGORIAS}
    for i in elegidas:
        puntajes[i] = rnd.randint(1, 10)
    return elegidas, puntajes


def instancia_de(fecha, ids):
    rows, _ = _fecha(fecha)
    return construir_instancia(rows, list(_conexiones()), candidatos=list(ids), prioritarias=())


def hora_para(fecha, t_max):
    _apertura, cierre = HORARIOS[fecha]
    return P.a_hora(P.hm(cierre) - t_max)


def prohibir_solver(monkeypatch):
    def falla(*_a, **_k):
        raise AssertionError("no debía llamarse al solver")

    monkeypatch.setattr(P, "resolver_op_variante", falla)


def verificar_respuesta(r):
    """Coherencia horaria, partición y totales de una respuesta 'ok'."""
    inicio = P.hm(r["hora_inicio"])
    previo = 0
    desde = ID_ENTRADA
    for orden, paso in enumerate(r["itinerario"], start=1):
        assert paso["orden"] == orden
        assert paso["desde_id"] == desde
        llegada = inicio + previo + paso["caminata_min"]
        assert paso["llegada"] == P.a_hora(llegada)
        assert paso["inicio_juego"] == P.a_hora(llegada + paso["espera_min"])
        assert paso["salida"] == P.a_hora(llegada + paso["espera_min"] + DURACION_ESTANDAR_JUEGO)
        assert paso["acumulado_min"] == (
            previo + paso["caminata_min"] + paso["espera_min"] + paso["duracion_min"]
        )
        assert paso["puntaje"] > 0
        previo = paso["acumulado_min"]
        desde = paso["id"]
    assert r["tiempo_total_min"] == previo <= r["t_max_min"]
    assert r["puntaje_total"] == sum(p["puntaje"] for p in r["itinerario"])
    assert r["n_visitadas"] == len(r["itinerario"])
    assert [t["hacia"] for t in r["tramos"]] == [p["id"] for p in r["itinerario"]]

    visitadas = [p["id"] for p in r["itinerario"]]
    no_incl = [n["id"] for n in r["no_incluidas"]]
    assert len(set(visitadas)) == len(visitadas)
    assert set(visitadas).isdisjoint(no_incl)
    assert len(visitadas) + len(no_incl) == r["n_candidatas"]
    assert all(n["puntaje"] > 0 for n in r["no_incluidas"])
    excluidas = {e["id"] for e in r["excluidas"]}
    assert excluidas.isdisjoint(visitadas) and excluidas.isdisjoint(no_incl)
    assert all(e["nombre"] != P.NOMBRE_ENTRADA for e in r["excluidas"])
    assert ID_ENTRADA not in excluidas


def verificar_ruta_factible(inst, pasos, puntajes, t_max):
    """La ruta usa arcos de la instancia, no repite nodos y su costo es Σ t ≤ T_max."""
    actual = inst.id_entrada
    acumulado = 0
    vistos = set()
    for paso in pasos:
        j = paso["id"]
        assert j not in vistos and puntajes[j] > 0
        vistos.add(j)
        assert paso["desde_id"] == actual
        assert paso["caminata_min"] == inst.dist_caminata[actual][j]
        assert paso["espera_min"] == inst.tiempos_espera[j]
        acumulado += inst.t[actual, j]
        assert paso["acumulado_min"] == acumulado
        actual = j
    assert acumulado <= t_max
    return sum(puntajes[p["id"]] for p in pasos)


# ---------------------------------------------------------------------------
# Perfiles
# ---------------------------------------------------------------------------
def test_categorias_cubren_exactamente_las_candidatas():
    union = set()
    for fecha in FECHAS:
        union |= set(_fecha(fecha)[1])
    assert set(perfiles.CATEGORIAS) == union
    assert len(union) == 32
    assert set(perfiles.CATEGORIAS.values()) == set(perfiles.TIPOS_CATEGORIA)


def test_perfiles_validos():
    assert list(perfiles.PERFILES) == [
        "por_defecto", "nino_adolescente", "joven", "grupo_familiar", "grupo_amigos",
    ]
    for nombre, perfil in perfiles.PERFILES.items():
        assert set(perfil["puntajes"]) == set(perfiles.TIPOS_CATEGORIA), nombre
        assert all(perfiles.es_puntaje_valido(p) and p > 0 for p in perfil["puntajes"].values())


@pytest.mark.parametrize("fecha", FECHAS)
def test_por_defecto_todos_cinco(fecha):
    pp = perfiles.puntajes_perfil("por_defecto", fecha)
    assert list(pp) == list(_fecha(fecha)[1])
    assert set(pp.values()) == {5}


def test_perfil_y_puntajes_sobrescriben():
    base = perfiles.puntajes_base("joven")
    assert base[BIG_THUNDER] == 10 and base[HYPERSPACE] == 10
    combinados = perfiles.combinar("joven", {BIG_THUNDER: 3})
    assert combinados[BIG_THUNDER] == 3
    assert {k: v for k, v in combinados.items() if k != BIG_THUNDER} == {
        k: v for k, v in base.items() if k != BIG_THUNDER
    }
    assert perfiles.combinar(None, None) == perfiles.puntajes_base("por_defecto")


@pytest.mark.parametrize(
    "puntajes",
    [{"no-existe": 5}, {ID_ENTRADA: 5}, {BIG_THUNDER: 11}, {BIG_THUNDER: -1},
     {BIG_THUNDER: 2.5}, {BIG_THUNDER: True}, {BIG_THUNDER: "5"}, [BIG_THUNDER]],
)
def test_puntajes_invalidos(monkeypatch, puntajes):
    prohibir_solver(monkeypatch)
    with pytest.raises(ValueError):
        P.planificar_op("2026-11-02", "10:00", puntajes=puntajes)


def test_perfil_y_fecha_invalidos(monkeypatch):
    prohibir_solver(monkeypatch)
    with pytest.raises(ValueError):
        P.planificar_op("2026-11-02", "10:00", perfil="jubilado")
    with pytest.raises(ValueError):
        P.planificar_op("2026-11-06", "10:00")
    with pytest.raises(ValueError):
        P.planificar_op("2026-11-02", "25:00")


# ---------------------------------------------------------------------------
# Estados sin solver
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("hora", ["08:00", "09:29", "21:00", "23:30"])
def test_hora_invalida_sin_solver(monkeypatch, hora):
    prohibir_solver(monkeypatch)
    r = P.planificar_op("2026-11-02", hora)
    assert r["estado"] == "hora_invalida"
    assert r["t_max_min"] is None and r["itinerario"] == [] and r["metodo"] is None


def test_sin_tiempo_sin_solver(monkeypatch):
    prohibir_solver(monkeypatch)
    r = P.planificar_op("2026-11-02", "20:59", perfil="grupo_familiar")
    assert r["estado"] == "sin_tiempo"
    assert r["t_max_min"] == 1
    assert r["itinerario"] == [] and r["puntaje_total"] == 0
    assert r["n_candidatas"] == 31 and len(r["no_incluidas"]) == 31
    assert r["metodo"] is None and r["brecha_puntos"] is None


def test_sin_candidatas(monkeypatch):
    prohibir_solver(monkeypatch)
    ceros = {i: 0 for i in perfiles.CATEGORIAS}
    r = P.planificar_op("2026-11-03", "10:00", puntajes=ceros)
    assert r["estado"] == "sin_candidatas"
    assert r["n_candidatas"] == 0 and r["no_incluidas"] == []
    assert sum(e["motivo"] == "puntaje_cero" for e in r["excluidas"]) == 31


# ---------------------------------------------------------------------------
# Puntajes en la respuesta
# ---------------------------------------------------------------------------
def test_puntaje_cero_excluye():
    elegidas, puntajes = sub_puntajes("2026-11-03", 8, 7)
    puntajes[elegidas[0]] = 0
    r = P.planificar_op("2026-11-03", "18:00", puntajes=puntajes)
    assert r["estado"] == "ok" and r["metodo"] == "milp"
    motivos = {e["id"]: e["motivo"] for e in r["excluidas"]}
    assert motivos[elegidas[0]] == "puntaje_cero"
    assert r["n_candidatas"] == 7
    assert sum(m == "estacion" for m in motivos.values()) == 3
    assert sum(m == "puntaje_cero" for m in motivos.values()) == 31 - 7
    verificar_respuesta(r)


def test_por_defecto_en_la_respuesta():
    r = P.planificar_op("2026-11-02", "20:30")
    assert r["perfil"] == "por_defecto"
    assert r["estado"] == "ok" and r["optimo_verificado"] is True
    assert {p["puntaje"] for p in r["itinerario"]} == {5}
    assert {n["puntaje"] for n in r["no_incluidas"]} == {5}
    verificar_respuesta(r)


def test_perfil_mas_puntajes_en_la_respuesta():
    r = P.planificar_op("2026-11-02", "20:30", perfil="joven", puntajes={HYPERSPACE: 0})
    assert r["perfil"] == "joven"
    base = perfiles.puntajes_base("joven")
    for paso in r["itinerario"] + r["no_incluidas"]:
        assert paso["puntaje"] == base[paso["id"]]
    assert {"id": HYPERSPACE, "nombre": "Star Wars Hyperspace Mountain",
            "motivo": "puntaje_cero"} in r["excluidas"]
    verificar_respuesta(r)


# ---------------------------------------------------------------------------
# Optimalidad y voraz contra Held-Karp
# ---------------------------------------------------------------------------
SUBINSTANCIAS = [("2026-11-01", 3), ("2026-11-02", 11), ("2026-11-04", 5), ("2026-11-05", 23)]


@pytest.mark.parametrize("fecha,semilla", SUBINSTANCIAS)
def test_optimo_igual_a_held_karp_y_voraz_acotada(fecha, semilla):
    elegidas, puntajes = sub_puntajes(fecha, 8, semilla)
    inst = instancia_de(fecha, elegidas)
    assert inst.juegos_candidatos == elegidas
    costos = costo_minimo_por_mascara(inst)
    completo = math.ceil(costos[-1])

    for fraccion in (0.25, 0.5, 0.8, 1.2):
        t_max = max(10, round(completo * fraccion))
        hora = hora_para(fecha, t_max)
        r = P.planificar_op(fecha, hora, puntajes=puntajes)
        hk, _costo, _k = optimo_hk_puntaje(inst, costos, puntajes, t_max)
        assert r["t_max_min"] == t_max
        assert r["metodo"] == "milp" and r["optimo_verificado"] and r["brecha_puntos"] is None
        assert r["puntaje_total"] == hk, (fecha, hora, t_max)
        verificar_respuesta(r)

        pasos = voraz_razon(inst, puntajes, t_max)
        assert pasos, "si algo cabe, la voraz visita al menos una"
        assert verificar_ruta_factible(inst, pasos, puntajes, t_max) <= hk
        print(f"{fecha} T={t_max}: óptimo={hk} voraz={sum(puntajes[p['id']] for p in pasos)}")


def test_voraz_vacia_si_nada_cabe():
    elegidas, puntajes = sub_puntajes("2026-11-02", 8, 1)
    inst = instancia_de("2026-11-02", elegidas)
    assert voraz_razon(inst, puntajes, 2) == []


# ---------------------------------------------------------------------------
# time_limit: método y brecha
# ---------------------------------------------------------------------------
def solver_cortado(con_solucion, desplazamiento_dual=-7.0, registro=None):
    """resolver_op_variante falso: resuelve de verdad y luego simula que HiGHS se cortó por
    tiempo (status 1), con o sin solución entera, y una cota dual más floja."""
    real = F.resolver_op_variante

    def falso(inst, t_max, variante, puntajes=None, time_limit=None):
        if registro is not None:
            registro.append(time_limit)
        r = real(inst, t_max, variante, puntajes, None)
        res = SimpleNamespace(
            status=1,
            success=False,
            x=r.res.x if con_solucion else None,
            mip_dual_bound=r.res.mip_dual_bound + desplazamiento_dual,
            mip_gap=0.1,
        )
        return dataclasses.replace(
            r, res=res, sol=r.sol if con_solucion else None, time_limit=time_limit
        )

    return falso


def test_limite_con_solucion_es_milp_limite(monkeypatch):
    elegidas, puntajes = sub_puntajes("2026-11-03", 8, 4)
    referencia = P.planificar_op("2026-11-03", "19:30", puntajes=puntajes)
    registro = []
    monkeypatch.setattr(P, "resolver_op_variante", solver_cortado(True, registro=registro))

    r = P.planificar_op("2026-11-03", "19:30", puntajes=puntajes, time_limit=3)
    assert registro == [3]
    assert r["metodo"] == "milp_limite" and r["optimo_verificado"] is False
    assert r["brecha_puntos"] is not None and r["brecha_puntos"] >= 0
    # Cota dual 7 unidades más floja ⇒ ⌊−L + 1/2⌋ = P* + 7.
    assert r["brecha_puntos"] == 7
    assert r["puntaje_total"] == referencia["puntaje_total"]
    assert [p["id"] for p in r["itinerario"]] == [p["id"] for p in referencia["itinerario"]]
    verificar_respuesta(r)


def test_limite_sin_solucion_es_voraz(monkeypatch):
    elegidas, puntajes = sub_puntajes("2026-11-03", 8, 4)
    monkeypatch.setattr(P, "resolver_op_variante", solver_cortado(False))
    r = P.planificar_op("2026-11-03", "19:30", puntajes=puntajes, time_limit=3)
    assert r["estado"] == "ok" and r["metodo"] == "voraz"
    assert r["optimo_verificado"] is False and r["brecha_puntos"] >= 0

    inst = instancia_de("2026-11-03", elegidas)
    pasos = voraz_razon(inst, puntajes, r["t_max_min"])
    assert [p["id"] for p in r["itinerario"]] == [p["id"] for p in pasos]
    verificar_respuesta(r)


def test_voraz_sin_cota_dual_usa_cota_trivial(monkeypatch):
    elegidas, puntajes = sub_puntajes("2026-11-03", 8, 4)
    monkeypatch.setattr(
        P, "resolver_op_variante", solver_cortado(False, desplazamiento_dual=-math.inf)
    )
    r = P.planificar_op("2026-11-03", "19:30", puntajes=puntajes, time_limit=3)
    assert r["metodo"] == "voraz"
    inst = instancia_de("2026-11-03", elegidas)
    cabe_sola = sum(puntajes[j] for j in elegidas if inst.t[ID_ENTRADA, j] <= r["t_max_min"])
    assert r["brecha_puntos"] == cabe_sola - r["puntaje_total"]


def test_time_limit_llega_al_solver(monkeypatch):
    registro = []
    real = F.resolver_op_variante

    def espia(inst, t_max, variante, puntajes=None, time_limit=None):
        registro.append((variante, time_limit))
        return real(inst, t_max, variante, puntajes, time_limit)

    monkeypatch.setattr(P, "resolver_op_variante", espia)
    _elegidas, puntajes = sub_puntajes("2026-11-05", 6, 9)
    P.planificar_op("2026-11-05", "19:00", puntajes=puntajes, time_limit=12.5)
    P.planificar_op("2026-11-05", "19:00", puntajes=puntajes)
    assert registro == [("F0", 12.5), ("F0", None)]


def test_cota_superior_puntaje():
    # L = −P* + ε·T* con ε·T* ∈ [0, 1/2] ⇒ ⌊−L + 1/2⌋ = P*.
    assert P.cota_superior_puntaje(-40.0) == 40
    assert P.cota_superior_puntaje(-40.0 + 0.5) == 40
    assert P.cota_superior_puntaje(-40.0 + 0.49) == 40
    assert P.cota_superior_puntaje(None) is None
    assert P.cota_superior_puntaje(-math.inf) is None


# ---------------------------------------------------------------------------
# Perfil real completo (más lento)
# ---------------------------------------------------------------------------
@pytest.mark.perf
@pytest.mark.parametrize(
    "fecha,hora,perfil",
    [("2026-11-03", "19:00", "joven"), ("2026-11-02", "18:30", "grupo_familiar")],
)
def test_perfil_real_coherente(fecha, hora, perfil):
    r = P.planificar_op(fecha, hora, perfil=perfil, time_limit=60)
    assert r["estado"] == "ok"
    verificar_respuesta(r)
    print(f"{fecha} {hora} {perfil}: {r['metodo']} puntaje={r['puntaje_total']} "
          f"visitadas={r['n_visitadas']} {r['calculo_ms']} ms")
