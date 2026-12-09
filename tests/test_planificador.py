"""Pruebas de la regla de descarte por prefijos (Fase 2).

Cubren: equivalencia con los mocks del diseño, monotonía de la factibilidad, validez del
certificado heurístico de factibilidad, equivalencia entre la búsqueda con certificado y la
búsqueda binaria pura, el ancla dual de LB_mon, validaciones, coherencia horaria y
rendimiento. Necesitan el contenedor PostgreSQL arriba (solo lectura).

Sobre los umbrales de rendimiento: con las podas de api/planificador.py cada petición hace
1-2 resoluciones del MILP, y el coste restante es la resolución FINAL (la que produce el
itinerario), que es obligatoria. Medido en este equipo con las 36 atracciones y T_max
máximo: 3.3 s (11-01), 10.7-11.8 s (11-02), 6.2 s (11-03), 27-30 s (11-04), 3.8 s (11-05);
y en los casos «casi caben» 15.7 s (12:00), 4.7 s (13:00), 7.1 s (14:00). 2026-11-04 es la
fecha con menos espera acumulada (465 min frente a ~500), así que con T_max=690 queda más
holgura, la región factible es mayor y a HiGHS le cuesta más cerrar la optimalidad. Los
umbrales de abajo se fijaron sobre esas medidas; la tabla se imprime siempre, así que una
regresión real se ve aunque el umbral sea holgado.
"""
import json
import os
import random
import time
import warnings

import pytest

from api import config, optimizador
from api import planificador as P
from api.config import ID_ENTRADA
from api.optimizador import construir_instancia

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCKS = os.path.join(RAIZ, "data", "mock")


def mock(nombre):
    with open(os.path.join(MOCKS, nombre), encoding="utf-8") as f:
        return json.load(f)


def ctx_de(fecha, hora, seleccion):
    apertura, cierre = config.HORARIOS[fecha]
    return P.contexto_para(fecha, P.hm(cierre) - P.hm(hora), seleccion)


# ---------------------------------------------------------------------------
# 1. Equivalencia con los mocks del diseño
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("archivo", ["route_ok.json", "route_parcial.json"])
def test_coincide_con_el_mock(archivo):
    esperado = mock(archivo)
    pedido = esperado["_request"]
    S = pedido["seleccion"]

    obtenido = P.planificar(pedido["fecha"], pedido["hora_inicio"], S)

    assert obtenido.estado == esperado["estado"]
    assert obtenido.t_max_min == esperado["t_max_min"]
    assert obtenido.tiempo_total_min == esperado["tiempo_total_min"]

    ids_obtenidos = [p.id for p in obtenido.itinerario]
    assert set(ids_obtenidos) == {p["id"] for p in esperado["itinerario"]}

    # Las descartadas del mock están en orden inverso (se generaron quitando una a una desde
    # el final); se compara el conjunto y, aparte, que el orden propio sea exactamente S[k*:].
    ids_descartados = [d.id for d in obtenido.descartadas]
    assert set(ids_descartados) == {d["id"] for d in esperado["descartadas"]}
    k = len(obtenido.itinerario)
    assert ids_descartados == S[k:]

    orden_mock = [p["id"] for p in esperado["itinerario"]]
    if ids_obtenidos != orden_mock:
        aviso = (
            f"{archivo}: el ORDEN del itinerario difiere del mock pero el tiempo total "
            f"coincide ({obtenido.tiempo_total_min} min) -> óptimos alternativos.\n"
            f"  mock:     {orden_mock}\n  obtenido: {ids_obtenidos}"
        )
        print(aviso)
        warnings.warn(aviso)

    print(
        f"{archivo}: estado={obtenido.estado} total={obtenido.tiempo_total_min} "
        f"resoluciones_milp={obtenido.resoluciones_milp} gap_min={obtenido.gap_min} "
        f"calculo_ms={obtenido.calculo_ms}"
    )


# ---------------------------------------------------------------------------
# 2. Monotonía: lineal exacta vs binaria (con y sin certificado)
# ---------------------------------------------------------------------------
def test_monotonia_y_equivalencia_lineal():
    pedido = mock("route_parcial.json")["_request"]
    S = pedido["seleccion"]
    ctx = ctx_de(pedido["fecha"], pedido["hora_inicio"], S)

    factibles = []
    for k in range(len(S) + 1):
        if k == 0:
            factibles.append(True)
            continue
        ok, _, _ = P._resolver(ctx, k)
        factibles.append(ok)

    for anterior, siguiente in zip(factibles, factibles[1:]):
        assert anterior >= siguiente, f"factible(k) no es monótona: {factibles}"

    k_lineal = max(k for k, ok in enumerate(factibles) if ok)
    k_certificado = P.buscar_k_estrella(ctx, usar_certificado_ub=True).k
    k_puro = P.buscar_k_estrella(ctx, usar_certificado_ub=False).k

    print(f"factible(k) = {factibles}  k*_lineal={k_lineal}")
    assert k_lineal == k_certificado == k_puro


# ---------------------------------------------------------------------------
# 3. Validez del certificado heurístico de factibilidad
# ---------------------------------------------------------------------------
CASOS_CERTIFICADO = [("2026-11-01", "12:00"), ("2026-11-01", "14:00"), ("2026-11-02", "13:00")]


@pytest.mark.parametrize("fecha,hora", CASOS_CERTIFICADO)
def test_certificado_ub_es_valido(fecha, hora):
    S = seleccion_completa(fecha)
    ctx = ctx_de(fecha, hora, S)
    k_ub = max((k for k in range(1, len(S) + 1) if ctx.ubs[k] <= ctx.t_max), default=0)
    assert k_ub >= 1, "el certificado no disparó en este caso"

    orden, costo = P.ruta_heuristica(ctx, k_ub)
    assert len(orden) == k_ub
    assert set(orden) == set(S[:k_ub])

    # Recalcular el costo con los t_ij de la Instancia del MILP, no con los de la heurística.
    inst = construir_instancia(
        ctx.rows_atracciones, ctx.rows_conexiones, ID_ENTRADA, candidatos=S[:k_ub]
    )
    anterior = ID_ENTRADA
    costo_modelo = 0
    for j in orden:
        costo_modelo += inst.t[anterior, j]
        anterior = j

    assert costo_modelo == costo
    assert costo_modelo <= ctx.t_max
    print(f"{fecha} {hora}: k_ub={k_ub} costo_heuristico={costo_modelo} <= T_max={ctx.t_max}")


# ---------------------------------------------------------------------------
# 4. Equivalencia certificado UB vs búsqueda binaria pura
# ---------------------------------------------------------------------------
def seleccion_completa(fecha):
    from api import datos

    park = datos.cargar_park()
    return [n["id"] for n in park["nodos"] if n["id"] != ID_ENTRADA]


def test_equivalencia_con_busqueda_pura():
    todas = seleccion_completa("2026-11-01")
    azar = random.Random(20261108)
    # Horas repartidas entre la apertura y el cierre para que salgan casos ok Y parciales.
    horas = ["10:00", "13:00", "16:00", "18:30", "19:30", "20:15"]
    filas = []
    for caso in range(20):
        tamano = azar.randint(5, 18)
        S = azar.sample(todas, tamano)
        fecha = azar.choice(sorted(config.HORARIOS))
        hora = azar.choice(horas)
        ctx = ctx_de(fecha, hora, S)
        con = P.buscar_k_estrella(ctx, usar_certificado_ub=True)
        sin = P.buscar_k_estrella(ctx, usar_certificado_ub=False)
        filas.append(
            (caso, fecha, hora, ctx.t_max, tamano, con.k, con.resoluciones_milp, sin.resoluciones_milp)
        )
        assert con.k == sin.k, f"caso {caso}: k* con certificado {con.k} != puro {sin.k}"

    print("\ncaso fecha      hora  T_max  |S|  k*  res_con  res_sin")
    for fila in filas:
        print("%4d %s %s %6d %4d %3d %7d %8d" % fila)

    parciales = [f for f in filas if f[5] < f[4]]
    print(f"casos parciales (k* < |S|): {len(parciales)} de {len(filas)}")
    assert len(parciales) >= 5, "la muestra no ejercita la rama parcial"
    assert any(f[5] == f[4] for f in filas), "la muestra no ejercita la rama ok"


# ---------------------------------------------------------------------------
# 5. Ancla dual: T_inf <= T_primal
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "fecha,hora,k", [("2026-11-01", "12:00", 33), ("2026-11-01", "13:00", 28), ("2026-11-01", "14:00", 26)]
)
def test_ancla_dual_no_supera_al_primal(fecha, hora, k):
    S = seleccion_completa(fecha)
    ctx = ctx_de(fecha, hora, S)
    ok, info, segundos = P._resolver(ctx, k)
    assert ok
    assert info["t_inf"] is not None
    assert info["t_inf"] <= info["t_primal"]
    print(
        f"{fecha} {hora} k={k}: T_primal={info['t_primal']} T_inf={info['t_inf']} "
        f"brecha={info['t_primal'] - info['t_inf']} min ({segundos:.2f}s)"
    )


# ---------------------------------------------------------------------------
# 6. Hora inválida sin tocar el solver
# ---------------------------------------------------------------------------
def test_hora_invalida_no_llama_al_solver(monkeypatch):
    def prohibido(*_a, **_k):
        raise AssertionError("no se debe llamar al solver con hora inválida")

    monkeypatch.setattr(optimizador, "milp", prohibido)

    S = mock("route_hora_invalida.json")["_request"]["seleccion"]
    r = P.planificar("2026-11-01", "05:00", S)

    assert r.estado == "hora_invalida"
    assert r.mensaje == (
        "La hora de inicio no es compatible con el horario del parque (09:30–22:00)."
    )
    assert r.t_max_min is None
    assert r.resoluciones_milp == 0
    assert r.itinerario == [] and r.tramos == [] and r.descartadas == []


# ---------------------------------------------------------------------------
# 7. Validaciones (-> HTTP 422 en la Fase 3)
# ---------------------------------------------------------------------------
def test_validaciones():
    S = seleccion_completa("2026-11-01")
    casos = {
        "fecha fuera de catálogo": ("2026-11-06", "10:00", S[:2]),
        "fecha inexistente": ("2026-12-25", "10:00", S[:2]),
        "selección vacía": ("2026-11-01", "10:00", []),
        "ids repetidos": ("2026-11-01", "10:00", [S[0], S[0]]),
        "id desconocido": ("2026-11-01", "10:00", [S[0], "no-existe"]),
        "incluye la entrada": ("2026-11-01", "10:00", [S[0], ID_ENTRADA]),
        "más de 36": ("2026-11-01", "10:00", S + [S[0] + "-x"]),
        "hora mal formada": ("2026-11-01", "10h00", S[:2]),
    }
    for etiqueta, (fecha, hora, seleccion) in casos.items():
        with pytest.raises(P.ErrorValidacion) as exc:
            P.planificar(fecha, hora, seleccion)
        print(f"{etiqueta}: {exc.value.detalle}")


# ---------------------------------------------------------------------------
# 8. Coherencia horaria
# ---------------------------------------------------------------------------
def test_coherencia_horaria():
    pedido = mock("route_ok.json")["_request"]
    r = P.planificar(pedido["fecha"], pedido["hora_inicio"], pedido["seleccion"])
    minuto_inicio = P.hm(pedido["hora_inicio"])

    for paso in r.itinerario:
        assert P.hm(paso.inicio_juego) == P.hm(paso.llegada) + paso.espera_min
        assert P.hm(paso.salida) == P.hm(paso.inicio_juego) + paso.duracion_min
        assert P.hm(paso.salida) == minuto_inicio + paso.acumulado_min

    for actual, siguiente in zip(r.itinerario, r.itinerario[1:]):
        assert P.hm(actual.salida) + siguiente.caminata_min == P.hm(siguiente.llegada)

    assert P.hm(r.itinerario[-1].salida) == minuto_inicio + r.tiempo_total_min
    assert [t.hacia for t in r.tramos] == [p.id for p in r.itinerario]
    assert r.tramos[0].desde == ID_ENTRADA


# ---------------------------------------------------------------------------
# 9. sin_tiempo sin tocar el solver
# ---------------------------------------------------------------------------
def test_sin_tiempo(monkeypatch):
    S = seleccion_completa("2026-11-02")
    from api import datos

    inst = construir_instancia(datos.cargar_atracciones("2026-11-02"), datos.cargar_conexiones())
    lejana = next(j for j in S if inst.dist_caminata[ID_ENTRADA][j] > 2)
    resto = [j for j in S if j != lejana][:3]

    llamadas = []
    monkeypatch.setattr(optimizador, "milp", lambda *a, **k: llamadas.append(1))

    r = P.planificar("2026-11-02", "20:58", [lejana] + resto)

    assert r.estado == "sin_tiempo"
    assert r.mensaje == "El tiempo disponible no alcanza para la primera atracción seleccionada."
    assert r.resoluciones_milp == 0 and not llamadas
    assert r.t_max_min == 2
    assert [d.id for d in r.descartadas] == [lejana] + resto


# ---------------------------------------------------------------------------
# 10. Rendimiento
# ---------------------------------------------------------------------------
def tabla(titulo, r, pruebas):
    print(f"\n{titulo}")
    for k, decision, segundos in pruebas:
        print("    k=%2d  %-24s %6.2fs" % (k, decision, segundos))
    print(
        f"    -> estado={r.estado} k*={len(r.itinerario)} T={r.tiempo_total_min}/{r.t_max_min} "
        f"resoluciones_milp={r.resoluciones_milp} gap_min={r.gap_min} calculo_ms={r.calculo_ms}"
    )


def planificar_con_pruebas(fecha, hora, S):
    """planificar() una sola vez, quedándose además con la traza de pruebas del solver."""
    traza = []
    inicio = time.perf_counter()
    r = P.planificar(fecha, hora, S, traza=traza)
    return r, traza, time.perf_counter() - inicio


# Umbrales acordados tras medir (ver docstring del módulo): el coste irreducible es la
# resolución FINAL del MILP, que ninguna poda puede evitar. Máximos medidos: 30.2 s en la
# selección completa (2026-11-04, la fecha con menos espera acumulada y por tanto más
# holgura y más optimalidad que cerrar) y 15.7 s en los casos «casi caben».
UMBRAL_COMPLETA_MS = 35000
UMBRAL_CASI_CABEN_MS = 20000
UMBRAL_PRUEBA_INFACTIBLE_S = 12


@pytest.mark.perf
@pytest.mark.parametrize("fecha", sorted(config.HORARIOS))
def test_rendimiento_seleccion_completa(fecha):
    S = seleccion_completa(fecha)
    assert len(S) == 36
    apertura, cierre = config.HORARIOS[fecha]
    r, pruebas, segundos = planificar_con_pruebas(fecha, apertura, S)
    tabla(f"36 atracciones · {fecha} {apertura}-{cierre} (T_max={r.t_max_min})", r, pruebas)

    assert r.calculo_ms < UMBRAL_COMPLETA_MS, f"{r.calculo_ms} ms supera el umbral"
    for k, decision, segundos in pruebas:
        if decision == "INFACTIBLE":
            assert segundos < UMBRAL_PRUEBA_INFACTIBLE_S, (
                f"prueba infactible en k={k} tardó {segundos:.2f}s"
            )


@pytest.mark.perf
@pytest.mark.parametrize("hora,k_esperado", [("12:00", 33), ("13:00", 28), ("14:00", 26)])
def test_rendimiento_casi_caben(hora, k_esperado):
    S = seleccion_completa("2026-11-01")
    r, pruebas, segundos = planificar_con_pruebas("2026-11-01", hora, S)
    tabla(f"36 atracciones · 2026-11-01 {hora} (T_max={r.t_max_min}) k* esperado={k_esperado}", r, pruebas)

    assert r.estado == "parcial"
    assert len(r.itinerario) == k_esperado
    assert 25 <= len(r.itinerario) <= 34
    assert r.calculo_ms < UMBRAL_CASI_CABEN_MS, f"{r.calculo_ms} ms supera el umbral"
    for k, decision, segundos in pruebas:
        if decision == "INFACTIBLE":
            assert segundos < UMBRAL_PRUEBA_INFACTIBLE_S, (
                f"prueba infactible en k={k} tardó {segundos:.2f}s"
            )
