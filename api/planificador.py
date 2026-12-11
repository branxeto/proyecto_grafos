"""Planificador de rutas.

- `planificar_op` (Fase 3a, al final del módulo): OP con puntajes P_i ∈ [0, 10] por perfil,
  resuelto con F0 de api/formulaciones.py (POST /api/route).
- `planificar` (histórico, se conserva con sus tests): selección manual por prefijos.

Regla de descarte por prefijos: PREPROCESAMIENTO alrededor del MILP, sin tocar el modelo.

El frontend manda la selección en orden de prioridad. Si la selección completa no cabe en
T_max = cierre − hora_inicio, se conserva el PREFIJO más largo que sí cabe (S[:k*]) y el
resto se descarta, en ese mismo orden. La formulación de api/optimizador.py se usa tal cual
y el itinerario devuelto es SIEMPRE la solución óptima del MILP para S[:k*].

Notación: S es la selección en orden, unit(j) = espera_j + DURACION_ESTANDAR_JUEGO,
d = métrica de caminos más cortos (Instancia.dist_caminata) y T(k) = óptimo de Σ t·x para
el prefijo S[:k]. Con candidatos = obligatorias = S[:k] todas las y quedan fijas en 1, así
que el MILP minimiza exactamente Σ t·x y del objetivo se recupera T = (obj + k)/ε.

-------------------------------------------------------------------------------------------
1. MONOTONÍA DE LA FACTIBILIDAD
-------------------------------------------------------------------------------------------
Si S[:k+1] es factible, al borrar del recorrido el nodo v = S[k] queda un recorrido que
visita exactamente S[:k] y que cuesta unit(v) + d(a,v) + d(v,b) − d(a,b) ≥ 0 menos, porque d
es una métrica de camino más corto (desigualdad triangular). Luego Factible(k) es NO
CRECIENTE en k, y T(k) ≤ T(k') para k ≤ k'. Eso habilita la búsqueda binaria de k*.

-------------------------------------------------------------------------------------------
2. CERTIFICADOS DE INFACTIBILIDAD (cotas inferiores de Σ t·x; si superan T_max, ese k es
   infactible y no hace falta llamar al solver). Se usa el máximo de:
-------------------------------------------------------------------------------------------
  LB_nodo(k) = Σ_{j∈S[:k]} ( unit(j) + min_{i∈{s}∪S[:k], i≠j} d(i,j) )
      Cada j visitado tiene exactamente un arco entrante (restricción 2 con y_j = 1).
  LB_mst(k)  = MST({s} ∪ S[:k]) + Σ_{j∈S[:k]} unit(j)
      Un camino hamiltoniano sobre ese conjunto de nodos es un árbol de expansión, así que
      su longitud no puede ser menor que el árbol de expansión mínima.
  LB_mon(k') = T_inf(k) + Σ_{v∈S[k:k']} unit(v)   con k el mayor prefijo ya resuelto
      Mismo argumento de borrado de nodos del punto 1.

CUIDADO CON EL ANCLA DE LB_mon: HiGHS termina con mip_rel_gap = 1e-4 por defecto sobre
−Σy + ε·Σt·x, así que el valor PRIMAL puede exceder el óptimo (medido: mip_gap ≈ 7–9e-5,
equivalente a 2–5 minutos). Anclar en el primal podría declarar infactible un prefijo que sí
es factible. Por eso se ancla en la cota DUAL:

    T_inf(k) = ceil( (res.mip_dual_bound + k)/ε − 1e-6 )

válida porque Σy = k en todo punto factible; el ceil aprovecha que los tiempos son enteros y
el −1e-6 evita que el redondeo de coma flotante infle la cota en un minuto. No se añade
ninguna opción al solver.

-------------------------------------------------------------------------------------------
3. CERTIFICADO DE FACTIBILIDAD (cota superior)
-------------------------------------------------------------------------------------------
Cualquier camino s→j₁→…→j_k que visite exactamente S[:k] es una solución factible del MILP
si Σ d(consecutivos) + Σ unit(j) ≤ T_max. Se construye con vecino más cercano + 2-opt sobre
d (~40 ms para los 36 prefijos). La heurística SOLO decide si un prefijo es factible: nunca
produce el itinerario que se devuelve, que siempre sale del MILP.
"""
import itertools
import math
import time
from dataclasses import dataclass, field

import networkx as nx

from api import config, datos, perfiles
from api.candidatas import candidatas_op_fecha
from api.config import DURACION_ESTANDAR_JUEGO as DURACION
from api.config import ID_ENTRADA
from api.formulaciones import nada_cabe, resolver_op_variante
from api.heuristica import voraz_razon
from api.optimizador import construir_instancia, reconstruir_itinerario, resolver_op

MAX_SELECCION = 36
TOPE_2OPT = 60


class ErrorValidacion(ValueError):
    """Petición inválida (la API la traduce a HTTP 422)."""

    def __init__(self, detalle):
        super().__init__(detalle)
        self.detalle = detalle


# ---------------------------------------------------------------------------
# Horas
# ---------------------------------------------------------------------------
def hm(hora):
    """'HH:MM' -> minutos desde medianoche."""
    try:
        h, m = hora.split(":")
        minutos = int(h) * 60 + int(m)
    except (AttributeError, ValueError):
        raise ErrorValidacion(f"Hora inválida: {hora!r} (se espera HH:MM).")
    if not (0 <= minutos < 24 * 60):
        raise ErrorValidacion(f"Hora fuera de rango: {hora!r}.")
    return minutos


def a_hora(minutos):
    """Minutos desde medianoche -> 'HH:MM'."""
    return f"{(minutos // 60) % 24:02d}:{minutos % 60:02d}"


# ---------------------------------------------------------------------------
# Estructuras de salida
# ---------------------------------------------------------------------------
@dataclass
class PasoItinerario:
    orden: int
    id: str
    nombre: str
    desde_id: str
    llegada: str
    inicio_juego: str
    salida: str
    caminata_min: int
    espera_min: int
    duracion_min: int
    acumulado_min: int
    sin_dato_espera: bool


@dataclass
class Tramo:
    desde: str
    hacia: str
    minutos: int


@dataclass
class Descartada:
    id: str
    nombre: str


@dataclass
class RespuestaRuta:
    estado: str
    mensaje: str
    t_max_min: int
    tiempo_total_min: int
    calculo_ms: int
    resoluciones_milp: int
    gap_min: int
    itinerario: list
    tramos: list
    descartadas: list


@dataclass
class Contexto:
    inst: object
    S: list
    t_max: int
    unit: dict
    ids_con_espera: set
    rows_atracciones: list
    rows_conexiones: list
    ubs: list = field(default_factory=list)
    lbs: list = field(default_factory=list)


@dataclass
class ResultadoBusqueda:
    k: int
    pasos: list
    t_primal: int
    t_inf: int
    resoluciones_milp: int
    pruebas: list


# ---------------------------------------------------------------------------
# Certificados
# ---------------------------------------------------------------------------
def ruta_heuristica(ctx, k):
    """Camino s→j₁→…→j_k por vecino más cercano + 2-opt. Devuelve (orden, costo)."""
    dist = ctx.inst.dist_caminata
    sub = ctx.S[:k]
    if not sub:
        return [], 0

    pendientes = set(sub)
    actual = ID_ENTRADA
    orden = []
    while pendientes:
        siguiente = min(pendientes, key=lambda j: dist[actual][j])
        orden.append(siguiente)
        pendientes.discard(siguiente)
        actual = siguiente

    def largo(camino):
        total = dist[ID_ENTRADA][camino[0]]
        for a, b in zip(camino, camino[1:]):
            total += dist[a][b]
        return total

    mejor = largo(orden)
    vueltas = 0
    cambio = True
    while cambio and vueltas < TOPE_2OPT:
        cambio = False
        vueltas += 1
        for i in range(len(orden) - 1):
            for j in range(i + 1, len(orden)):
                candidato = orden[:i] + orden[i:j + 1][::-1] + orden[j + 1:]
                largo_candidato = largo(candidato)
                if largo_candidato < mejor:
                    orden, mejor = candidato, largo_candidato
                    cambio = True

    return orden, mejor + sum(ctx.unit[j] for j in sub)


def cota_inferior(ctx, k):
    """max(LB_nodo, LB_mst): cota inferior válida de Σ t·x para el prefijo S[:k]."""
    dist = ctx.inst.dist_caminata
    sub = ctx.S[:k]
    if not sub:
        return 0

    esperas = sum(ctx.unit[j] for j in sub)
    nodos = [ID_ENTRADA] + sub

    lb_nodo = esperas + sum(
        min(dist[i][j] for i in nodos if i != j) for j in sub
    )

    g = nx.Graph()
    g.add_nodes_from(nodos)
    for a, b in itertools.combinations(nodos, 2):
        g.add_edge(a, b, weight=dist[a][b])
    mst = sum(datos_arista["weight"] for *_, datos_arista in nx.minimum_spanning_edges(g, data=True))
    lb_mst = esperas + mst

    return max(lb_nodo, lb_mst)


def t_inf_desde_dual(res, k, t_max):
    """Cota inferior de T(k) a partir de la cota dual del solver (ver docstring del módulo)."""
    dual = getattr(res, "mip_dual_bound", None)
    if dual is None:
        return None
    epsilon = 1.0 / (2.0 * t_max)
    return math.ceil((dual + k) / epsilon - 1e-6)


def cota_monotona(ctx, ancla, k):
    """LB_mon(k) = T_inf(ancla.k) + Σ unit(v) para v en S[ancla.k:k]. 0 si no hay ancla."""
    if ancla is None or ancla["t_inf"] is None or k <= ancla["k"]:
        return 0
    return ancla["t_inf"] + sum(ctx.unit[v] for v in ctx.S[ancla["k"]:k])


# ---------------------------------------------------------------------------
# Búsqueda del mayor prefijo factible
# ---------------------------------------------------------------------------
def _describir(factible, info):
    return "factible T=%d" % info["t_primal"] if factible else "INFACTIBLE"


def _resolver(ctx, k):
    """Resuelve el MILP para el prefijo S[:k]. Devuelve (factible, info, segundos)."""
    sub = ctx.S[:k]
    inst = construir_instancia(
        ctx.rows_atracciones, ctx.rows_conexiones, ID_ENTRADA, candidatos=sub
    )
    inicio = time.perf_counter()
    salida = resolver_op(inst, ctx.t_max, obligatorias=sub)
    segundos = time.perf_counter() - inicio

    if not salida.success:
        return False, None, segundos

    pasos = reconstruir_itinerario(inst, salida.res.x)
    info = {
        "k": k,
        "pasos": pasos,
        "t_primal": pasos[-1]["acumulado_min"] if pasos else 0,
        "t_inf": t_inf_desde_dual(salida.res, k, ctx.t_max),
        "inst": inst,
    }
    return True, info, segundos


def preparar_cotas(ctx):
    """Precalcula UB(k) y LB(k) para k = 0..|S| (sin tocar el solver)."""
    ctx.ubs = [0] + [ruta_heuristica(ctx, k)[1] for k in range(1, len(ctx.S) + 1)]
    ctx.lbs = [0] + [cota_inferior(ctx, k) for k in range(1, len(ctx.S) + 1)]
    return ctx


def buscar_k_estrella(ctx, usar_certificado_ub=True):
    """Mayor k con S[:k] factible, resolviendo el MILP lo menos posible.

    `usar_certificado_ub=False` deja la búsqueda binaria pura (solo cotas inferiores): es el
    modo con el que los tests comprueban que el certificado heurístico no cambia el k*.
    """
    n = len(ctx.S)
    pruebas = []
    resoluciones = 0

    # k_lb = min{k : LB(k) > T_max} − 1. Se define así porque LB NO es monótona (al crecer k
    # hay más predecesores y los mínimos pueden bajar); lo monótono es la factibilidad.
    k_lb = n
    for k in range(1, n + 1):
        if ctx.lbs[k] > ctx.t_max:
            k_lb = k - 1
            pruebas.append((k, "podado (cota inferior)", 0.0))
            break

    if k_lb == 0:
        return ResultadoBusqueda(0, [], None, None, 0, pruebas)

    k_ub = 0
    if usar_certificado_ub:
        for k in range(1, k_lb + 1):
            if ctx.ubs[k] <= ctx.t_max and k > k_ub:
                k_ub = k

    mejor = None
    lo, hi = k_ub, k_lb

    if lo >= 1:
        # Esta resolución hace falta igual si k* = k_ub, y su cota dual ancla LB_mon.
        factible, info, segundos = _resolver(ctx, lo)
        resoluciones += 1
        pruebas.append((lo, _describir(factible, info), segundos))
        if factible:
            mejor = info
        else:
            # No debería ocurrir (el certificado UB garantiza factibilidad); se degrada a
            # búsqueda binaria completa en vez de confiar en el certificado.
            hi, lo = lo - 1, 0

    while hi > lo:
        k = (lo + hi + 1) // 2
        if ctx.lbs[k] > ctx.t_max or cota_monotona(ctx, mejor, k) > ctx.t_max:
            pruebas.append((k, "podado (cota inferior)", 0.0))
            hi = k - 1
            continue
        if usar_certificado_ub and ctx.ubs[k] <= ctx.t_max:
            pruebas.append((k, "certificado UB", 0.0))
            lo = k
            continue
        factible, info, segundos = _resolver(ctx, k)
        resoluciones += 1
        pruebas.append((k, _describir(factible, info), segundos))
        if factible:
            mejor = info
            lo = k
        else:
            hi = k - 1

    k_estrella = lo
    while k_estrella >= 1 and (mejor is None or mejor["k"] != k_estrella):
        factible, info, segundos = _resolver(ctx, k_estrella)
        resoluciones += 1
        pruebas.append((k_estrella, _describir(factible, info), segundos))
        if factible:
            mejor = info
            break
        k_estrella -= 1

    if k_estrella == 0 or mejor is None:
        return ResultadoBusqueda(0, [], None, None, resoluciones, pruebas)

    return ResultadoBusqueda(
        k=k_estrella,
        pasos=mejor["pasos"],
        t_primal=mejor["t_primal"],
        t_inf=mejor["t_inf"],
        resoluciones_milp=resoluciones,
        pruebas=pruebas,
    )


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
def contexto_para(fecha, t_max, seleccion):
    """Carga la BD una sola vez, valida los ids contra el grafo y precalcula las cotas."""
    with datos.cursor() as cur:
        rows_atracciones = datos.cargar_atracciones(fecha, cur)
        rows_conexiones = datos.cargar_conexiones(cur)
        con_espera = datos.ids_con_espera(fecha, cur)

    inst = construir_instancia(rows_atracciones, rows_conexiones, ID_ENTRADA)
    desconocidos = [i for i in seleccion if i not in inst.grafo]
    if desconocidos:
        raise ErrorValidacion(f"Ids que no son nodos del grafo peatonal: {desconocidos}.")
    inalcanzables = [i for i in seleccion if i not in inst.dist_caminata[ID_ENTRADA]]
    if inalcanzables:
        raise ErrorValidacion(f"Ids inalcanzables desde la entrada: {inalcanzables}.")

    S = list(seleccion)
    return preparar_cotas(
        Contexto(
            inst=inst,
            S=S,
            t_max=t_max,
            unit={j: inst.tiempos_espera.get(j, 0) + DURACION for j in S},
            ids_con_espera=con_espera,
            rows_atracciones=rows_atracciones,
            rows_conexiones=rows_conexiones,
        )
    )


def _validar(fecha, seleccion):
    if fecha not in config.HORARIOS:
        raise ErrorValidacion(
            f"Fecha sin horario oficial: {fecha!r}. Disponibles: {sorted(config.HORARIOS)}."
        )
    if not isinstance(seleccion, (list, tuple)) or not seleccion:
        raise ErrorValidacion("La selección no puede estar vacía.")
    if len(set(seleccion)) != len(seleccion):
        raise ErrorValidacion("La selección tiene ids repetidos.")
    if len(seleccion) > MAX_SELECCION:
        raise ErrorValidacion(
            f"La selección supera el máximo de {MAX_SELECCION} atracciones ({len(seleccion)})."
        )
    if ID_ENTRADA in seleccion:
        raise ErrorValidacion("La entrada del parque no es seleccionable.")


def planificar(fecha, hora_inicio, seleccion, usar_certificado_ub=True, traza=None):
    """Planifica la visita y devuelve la RespuestaRuta del contrato de POST /api/route.

    `traza`, si se entrega, recibe la lista (k, decision, segundos) de las pruebas de
    factibilidad: diagnóstico para los tests, fuera del contrato de la API.
    """
    inicio = time.perf_counter()
    _validar(fecha, seleccion)
    apertura, cierre = config.HORARIOS[fecha]
    minuto_inicio = hm(hora_inicio)

    if not (hm(apertura) <= minuto_inicio < hm(cierre)):
        return RespuestaRuta(
            estado="hora_invalida",
            mensaje=(
                "La hora de inicio no es compatible con el horario del parque "
                f"({apertura}–{cierre})."
            ),
            t_max_min=None,
            tiempo_total_min=0,
            calculo_ms=round((time.perf_counter() - inicio) * 1000),
            resoluciones_milp=0,
            gap_min=0,
            itinerario=[],
            tramos=[],
            descartadas=[],
        )

    t_max = hm(cierre) - minuto_inicio

    ctx = contexto_para(fecha, t_max, seleccion)
    inst, S, con_espera = ctx.inst, ctx.S, ctx.ids_con_espera

    busqueda = buscar_k_estrella(ctx, usar_certificado_ub=usar_certificado_ub)
    if traza is not None:
        traza.extend(busqueda.pruebas)
    k = busqueda.k
    pasos = busqueda.pasos
    assert len(pasos) == k, f"el MILP devolvió {len(pasos)} pasos para k={k}"

    itinerario = []
    tramos = []
    acumulado_previo = 0
    for orden, paso in enumerate(pasos, start=1):
        llegada = minuto_inicio + acumulado_previo + paso["caminata_min"]
        inicio_juego = llegada + paso["espera_min"]
        salida = inicio_juego + paso["duracion_min"]
        itinerario.append(
            PasoItinerario(
                orden=orden,
                id=paso["id"],
                nombre=paso["nombre"],
                desde_id=paso["desde_id"],
                llegada=a_hora(llegada),
                inicio_juego=a_hora(inicio_juego),
                salida=a_hora(salida),
                caminata_min=paso["caminata_min"],
                espera_min=paso["espera_min"],
                duracion_min=paso["duracion_min"],
                acumulado_min=paso["acumulado_min"],
                sin_dato_espera=paso["id"] not in con_espera,
            )
        )
        tramos.append(
            Tramo(desde=paso["desde_id"], hacia=paso["id"], minutos=paso["caminata_min"])
        )
        acumulado_previo = paso["acumulado_min"]

    descartadas = [Descartada(id=i, nombre=inst.nombres.get(i, i)) for i in S[k:]]
    tiempo_total_min = pasos[-1]["acumulado_min"] if pasos else 0

    if k == 0:
        estado = "sin_tiempo"
        mensaje = "El tiempo disponible no alcanza para la primera atracción seleccionada."
    elif k < len(S):
        estado = "parcial"
        mensaje = f"{len(descartadas)} atracciones superan el tiempo máximo"
    else:
        estado = "ok"
        mensaje = (
            f"Itinerario calculado con éxito: {k} atracciones en "
            f"{tiempo_total_min} de {t_max} min disponibles."
        )

    gap_min = 0
    if busqueda.t_primal is not None and busqueda.t_inf is not None:
        gap_min = busqueda.t_primal - busqueda.t_inf

    return RespuestaRuta(
        estado=estado,
        mensaje=mensaje,
        t_max_min=t_max,
        tiempo_total_min=tiempo_total_min,
        calculo_ms=round((time.perf_counter() - inicio) * 1000),
        resoluciones_milp=busqueda.resoluciones_milp,
        gap_min=gap_min,
        itinerario=itinerario,
        tramos=tramos,
        descartadas=descartadas,
    )


# ===========================================================================
# OP con puntajes (Fase 3a): POST /api/route
# ===========================================================================
NOMBRE_ENTRADA = "Disneyland Railroad Main Street Station"


def _respuesta_op(estado, mensaje, fecha, hora_inicio, perfil, inicio, t_max=None, **campos):
    """Respuesta de planificar_op con valores vacíos por defecto (estados sin solver)."""
    respuesta = {
        "estado": estado,
        "mensaje": mensaje,
        "fecha": fecha,
        "hora_inicio": hora_inicio,
        "perfil": perfil,
        "t_max_min": t_max,
        "tiempo_total_min": 0,
        "puntaje_total": 0,
        "n_candidatas": 0,
        "n_visitadas": 0,
        "calculo_ms": 0,
        "metodo": None,
        "optimo_verificado": None,
        "brecha_puntos": None,
        "itinerario": [],
        "tramos": [],
        "no_incluidas": [],
        "excluidas": [],
    }
    respuesta.update(campos)
    respuesta["calculo_ms"] = round((time.perf_counter() - inicio) * 1000)
    return respuesta


def cota_superior_puntaje(cota_dual):
    """Cota superior entera de Σ P·y a partir de la cota dual L del MILP de F0.

    El objetivo es min −Σ P_i·y_i + ε·Σ t·x con ε = 1/(2·T_max). En el óptimo (P*, T*) se
    cumple T* ≤ T_max, luego ε·T* ≤ 1/2, y la cota dual de HiGHS (minimización) satisface

        L ≤ −P* + ε·T* ≤ −P* + 1/2   ⇒   P* ≤ −L + 1/2   ⇒   P* ≤ ⌊−L + 1/2⌋,

    la última por ser P* entero. Devuelve None si L no existe o no es finita.
    """
    if cota_dual is None or not math.isfinite(cota_dual):
        return None
    return math.floor(-cota_dual + 0.5)


def planificar_op(fecha, hora_inicio, puntajes=None, perfil=None, time_limit=None):
    """Ruta del OP con puntajes para (fecha, hora_inicio). Devuelve el dict del contrato de
    POST /api/route.

    - Puntajes: los de `perfil` (None ⇒ "por_defecto", todos 5) sobrescritos por
      `puntajes` ({id: int}). Ids desconocidos o valores fuera de 0–10 / no enteros →
      ValueError (la API responde 422).
    - hora < apertura o ≥ cierre → "hora_invalida"; T_max = cierre − hora.
    - Candidatas = candidatas_op_fecha(fecha) ∩ {P > 0}. Vacío → "sin_candidatas";
      min_j t[e,j] > T_max → "sin_tiempo". Ninguno de los dos llama al solver.
    - F0 con `time_limit` (None ⇒ sin límite). metodo:
        "milp"        el solver certificó el óptimo (optimo_verificado = True);
        "milp_limite" se cortó por tiempo con una solución entera (aproximada);
        "voraz"       se cortó sin solución: ruta de heuristica.voraz_razon (aproximada).
    - brecha_puntos (solo si no es óptimo verificado): ⌊−L + 1/2⌋ − puntaje_total, con L la
      cota dual (ver cota_superior_puntaje). Si L no está disponible se usa la cota trivial
      Σ P_j de las candidatas que caben solas (t[e,j] ≤ T_max).
    """
    inicio = time.perf_counter()
    if fecha not in config.HORARIOS:
        raise ErrorValidacion(
            f"Fecha sin horario oficial: {fecha!r}. Disponibles: {sorted(config.HORARIOS)}."
        )
    minuto_inicio = hm(hora_inicio)
    hora_norm = a_hora(minuto_inicio)
    perfil = perfiles.PERFIL_DEFECTO if perfil is None else perfil
    puntajes_todos = perfiles.combinar(perfil, puntajes)

    apertura, cierre = config.HORARIOS[fecha]
    if not (hm(apertura) <= minuto_inicio < hm(cierre)):
        return _respuesta_op(
            "hora_invalida",
            f"La hora de inicio no es compatible con el horario del parque ({apertura}–{cierre}).",
            fecha, hora_norm, perfil, inicio,
        )
    t_max = hm(cierre) - minuto_inicio

    with datos.cursor() as cur:
        rows = datos.cargar_atracciones(fecha, cur)
        conexiones = datos.cargar_conexiones(cur)
        ids, excluidas_base = candidatas_op_fecha(fecha, cur)

    excluidas = [e for e in excluidas_base if e["nombre"] != NOMBRE_ENTRADA]
    nombres = {r[0]: r[1] for r in rows}
    puntajes_fecha = {i: puntajes_todos[i] for i in ids}
    positivas = [i for i in ids if puntajes_fecha[i] > 0]
    excluidas += [
        {"id": i, "nombre": nombres[i], "motivo": "puntaje_cero"}
        for i in ids if puntajes_fecha[i] == 0
    ]

    def no_incluidas(visitadas):
        return [
            {"id": i, "nombre": nombres[i], "puntaje": puntajes_fecha[i]}
            for i in positivas if i not in visitadas
        ]

    comunes = dict(n_candidatas=len(positivas), excluidas=excluidas)
    if not positivas:
        return _respuesta_op(
            "sin_candidatas", "Todas las atracciones tienen puntaje 0: no hay nada que visitar.",
            fecha, hora_norm, perfil, inicio, t_max, **comunes,
        )

    inst = construir_instancia(rows, conexiones, candidatos=ids, prioritarias=())
    inst_pos = construir_instancia(rows, conexiones, candidatos=positivas, prioritarias=())
    if nada_cabe(inst_pos, t_max):
        return _respuesta_op(
            "sin_tiempo",
            "El tiempo disponible no alcanza para ninguna atracción con puntaje mayor que 0.",
            fecha, hora_norm, perfil, inicio, t_max,
            no_incluidas=no_incluidas(set()), **comunes,
        )

    r = resolver_op_variante(inst, t_max, "F0", puntajes_fecha, time_limit)
    if r.estado == "optimo":
        metodo = "milp"
        pasos = reconstruir_itinerario(inst, r.sol)
    elif r.estado == "limite" and r.sol is not None:
        metodo = "milp_limite"
        pasos = reconstruir_itinerario(inst, r.sol)
    else:
        metodo = "voraz"
        pasos = voraz_razon(inst_pos, puntajes_fecha, t_max)

    itinerario = []
    tramos = []
    acumulado_previo = 0
    for orden, paso in enumerate(pasos, start=1):
        llegada = minuto_inicio + acumulado_previo + paso["caminata_min"]
        inicio_juego = llegada + paso["espera_min"]
        salida = inicio_juego + paso["duracion_min"]
        itinerario.append(
            {
                "orden": orden,
                "id": paso["id"],
                "nombre": paso["nombre"],
                "desde_id": paso["desde_id"],
                "llegada": a_hora(llegada),
                "inicio_juego": a_hora(inicio_juego),
                "salida": a_hora(salida),
                "caminata_min": paso["caminata_min"],
                "espera_min": paso["espera_min"],
                "duracion_min": paso["duracion_min"],
                "acumulado_min": paso["acumulado_min"],
                "sin_dato_espera": False,  # las candidatas siempre tienen dato de espera
                "puntaje": puntajes_fecha[paso["id"]],
            }
        )
        tramos.append(
            {"desde": paso["desde_id"], "hacia": paso["id"], "minutos": paso["caminata_min"]}
        )
        acumulado_previo = paso["acumulado_min"]

    puntaje_total = sum(p["puntaje"] for p in itinerario)
    tiempo_total = pasos[-1]["acumulado_min"] if pasos else 0
    optimo_verificado = metodo == "milp"

    brecha = None
    if not optimo_verificado:
        cota = cota_superior_puntaje(r.cota_dual)
        if cota is None:
            e = inst_pos.id_entrada
            cota = sum(puntajes_fecha[j] for j in positivas if inst_pos.t[e, j] <= t_max)
        brecha = max(0, cota - puntaje_total)

    n = len(itinerario)
    limite = "sin límite" if time_limit is None else f"{time_limit:g} s"
    if metodo == "milp":
        mensaje = (
            f"Ruta óptima: {n} atracciones, puntaje {puntaje_total}, "
            f"{tiempo_total} de {t_max} min."
        )
    elif metodo == "milp_limite":
        mensaje = (
            f"Ruta aproximada (el solver alcanzó el límite, {limite}): {n} atracciones, "
            f"puntaje {puntaje_total} (a lo más {brecha} puntos del óptimo)."
        )
    else:
        mensaje = (
            f"Ruta aproximada (heurística voraz; el solver no halló solución, {limite}): "
            f"{n} atracciones, puntaje {puntaje_total}."
        )

    return _respuesta_op(
        "ok", mensaje, fecha, hora_norm, perfil, inicio, t_max,
        tiempo_total_min=tiempo_total,
        puntaje_total=puntaje_total,
        n_visitadas=n,
        metodo=metodo,
        optimo_verificado=optimo_verificado,
        brecha_puntos=brecha,
        itinerario=itinerario,
        tramos=tramos,
        no_incluidas=no_incluidas({p["id"] for p in itinerario}),
        **comunes,
    )
