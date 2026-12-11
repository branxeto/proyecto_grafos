"""EXPERIMENTO: formulaciones equivalentes del OP libre (F0–F3) para comparar rendimiento,
con puntajes enteros P_i ∈ [0, 10] por atracción.

No reemplaza a api/optimizador.py (invariante 1 de CLAUDE.md): `resolver_op` y
`construir_instancia` quedan intactos y este módulo solo los usa como referencia
(`resolver_op` = F0 con P_i = 1). Todas las variantes resuelven el MISMO problema (mismo
conjunto de rutas factibles, mismo óptimo de Σ P·y) con la misma función objetivo
lexicográfica (min −Σ P_i·y_i + ε·Σt·x, ε = 1/(2·T_max)) y la misma llamada a
scipy.optimize.milp: sin opciones, salvo `time_limit` si se pide explícitamente (solo para
medir calidad bajo límite; el valor por defecto es None = sin límite).

Puntajes (`puntajes=None` ⇒ P_i = 1, comportamiento original): las candidatas con P = 0 se
quitan ANTES de armar el modelo (`filtrar_por_puntaje`), conservando el orden. El caso
"nada cabe" (ninguna candidata con t[e,j] ≤ T_max) se detecta antes del solver y se reporta
como `sin_tiempo` en las cuatro variantes: el modelo no tiene arco Entrada→FIN_VIRTUAL, así
que F0 sería infactible y el preprocesamiento de F1–F3 no dejaría candidatas.

- F0: réplica exacta de `resolver_op` (control). Mismas matrices, fila a fila.
- F1: F0 + preprocesamiento exacto (ver `preprocesar`) + cortes x_ij + x_ji ≤ 1.
- F2: F1 con el MTZ levantado de Desrochers–Laporte en lugar del MTZ ordinal.
- F3: F1 con MTZ por tiempo (variables a_i = minuto de término en i) en lugar del ordinal.

Las cuatro usan el mismo vector de decisión z = [x (arcos), y (nodos), aux (nodos)], donde
aux es u (orden) en F0–F2 y a (tiempo) en F3, y filas densas como `resolver_op`.
"""
import dataclasses
import time
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from api.optimizador import DUMMY_SINK, Instancia, SinCandidatos

VARIANTES = ("F0", "F1", "F2", "F3")
MIP_REL_GAP_HIGHS = 1e-4  # valor por defecto de HiGHS (no se pasa como opción)
PUNTAJE_MIN, PUNTAJE_MAX = 0, 10
_HOLGURA = 1e-9  # evita descartar por ruido de coma flotante


# ---------------------------------------------------------------------------
# Puntajes
# ---------------------------------------------------------------------------
def validar_puntajes(inst: Instancia, puntajes):
    """Comprueba que `puntajes` (dict id → int) cubra todas las candidatas de `inst` con
    enteros en [0, 10]. Los ids que no son candidatas se ignoran. Lanza ValueError."""
    if not isinstance(puntajes, dict):
        raise ValueError(f"puntajes debe ser un dict id → int, no {type(puntajes).__name__}.")
    faltan = [j for j in inst.juegos_candidatos if j not in puntajes]
    if faltan:
        raise ValueError(f"Faltan puntajes para {len(faltan)} candidatas: {faltan[:3]}…")
    for j in inst.juegos_candidatos:
        p = puntajes[j]
        if isinstance(p, (bool, np.bool_)) or not isinstance(p, (int, np.integer)):
            raise ValueError(f"Puntaje de {j} no es entero: {p!r}.")
        if not PUNTAJE_MIN <= p <= PUNTAJE_MAX:
            raise ValueError(f"Puntaje de {j} fuera de [{PUNTAJE_MIN}, {PUNTAJE_MAX}]: {p}.")


def filtrar_por_puntaje(inst: Instancia, puntajes):
    """Instancia sin las candidatas de puntaje 0 (ni sus arcos), conservando el orden de
    `juegos_candidatos` y `arcos_validos`: es la misma que daría
    `construir_instancia(candidatos=<las de puntaje > 0>)`, así que el orden de las filas del
    modelo se mantiene. Supone `validar_puntajes` ya hecho."""
    quedan = [j for j in inst.juegos_candidatos if puntajes[j] > 0]
    if len(quedan) == len(inst.juegos_candidatos):
        return inst
    conjunto = set(quedan) | {inst.id_entrada, DUMMY_SINK}
    arcos = [(i, j) for i, j in inst.arcos_validos if i in conjunto and j in conjunto]
    return dataclasses.replace(
        inst,
        juegos_candidatos=quedan,
        arcos_validos=arcos,
        t={a: inst.t[a] for a in arcos},
    )


def nada_cabe(inst: Instancia, T_max):
    """True si ninguna candidata se alcanza (y juega) dentro de T_max: t[e,j] > T_max ∀j.

    Es exactamente el caso infactible de F0: si existe j con t[e,j] ≤ T_max, la ruta
    e → j → FIN cumple todas las restricciones; si no, toda ruta usa algún e→j (1a) y
    Σt ≥ t[e,j] > T_max (t ≥ 0). En F1–F3 es el caso en que `preprocesar` no deja candidatas.
    """
    e = inst.id_entrada
    return all(inst.t[e, j] > T_max + _HOLGURA for j in inst.juegos_candidatos)


# ---------------------------------------------------------------------------
# Preprocesamiento exacto
# ---------------------------------------------------------------------------
def preprocesar(inst: Instancia, T_max):
    """Quita nodos y arcos que ninguna ruta factible puede usar. Devuelve
    (inst_reducida, nodos_quitados, arcos_quitados), conservando el orden original.

    Reglas (e = entrada):
      - nodo j con t[e,j] > T_max;
      - arco (i,j) entre candidatas con t[e,i] + t[i,j] > T_max;
      - los arcos e→j y j→FIN se van junto con su nodo j.

    Por qué es exacto: t[a,b] = d_walk(a,b) + espera_b + 3, donde d_walk es la matriz de
    caminos más cortos (Dijkstra) de un grafo con pesos ≥ 0, así que cumple la desigualdad
    triangular, y espera_b + 3 ≥ 0. Para cualquier ruta factible e → v1 → … → vk = i:

        Σ t = Σ d_walk(v_{l-1}, v_l) + Σ (espera_{v_l} + 3)
            ≥ d_walk(e, i) + espera_i + 3 = t[e, i]

    (triangular en la primera suma; en la segunda se descartan términos ≥ 0 salvo el de i).
    Es decir, llegar a i (y jugarlo) cuesta al menos t[e,i]. Como el presupuesto exige
    Σ t·x ≤ T_max, un nodo visitado cumple t[e,j] ≤ T_max y un arco usado (i,j) cumple
    t[e,i] + t[i,j] ≤ T_max. Lo eliminado vale 0 en toda solución factible: el conjunto
    factible (y por tanto el óptimo) no cambia.
    """
    e = inst.id_entrada
    negativas = [j for j in inst.juegos_candidatos if inst.tiempos_espera.get(j, 0) < 0]
    if negativas:
        raise ValueError(f"Esperas negativas: el preprocesamiento no sería exacto ({negativas}).")

    holgura = _HOLGURA
    quedan = [j for j in inst.juegos_candidatos if inst.t[e, j] <= T_max + holgura]
    if not quedan:
        raise SinCandidatos()
    conjunto = set(quedan)

    arcos = []
    for i, j in inst.arcos_validos:
        if i == e:
            ok = j in conjunto
        elif j == DUMMY_SINK:
            ok = i in conjunto
        else:
            ok = (
                i in conjunto
                and j in conjunto
                and inst.t[e, i] + inst.t[i, j] <= T_max + holgura
            )
        if ok:
            arcos.append((i, j))

    reducida = dataclasses.replace(
        inst,
        juegos_candidatos=quedan,
        arcos_validos=arcos,
        t={a: inst.t[a] for a in arcos},
    )
    nodos_quitados = len(inst.juegos_candidatos) - len(quedan)
    arcos_quitados = len(inst.arcos_validos) - len(arcos)
    return reducida, nodos_quitados, arcos_quitados


# ---------------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------------
@dataclass
class Modelo:
    variante: str
    inst_modelo: Instancia  # instancia sobre la que se armó (reducida en F1–F3)
    c: np.ndarray
    integrality: np.ndarray
    lb: np.ndarray
    ub: np.ndarray
    A: np.ndarray
    lhs: list
    rhs: list
    idx_x: dict
    idx_y: dict
    idx_aux: dict  # u (F0–F2) o a (F3)
    num_juegos: int
    nodos_quitados: int = 0
    arcos_quitados: int = 0


def armar_modelo(inst: Instancia, T_max, variante, pesos=None):
    """Arma c, cotas, integralidad y A·z ∈ [lhs, rhs] de la variante pedida.

    Orden de filas (idéntico a resolver_op en F0): 1a, 1b, (entrante, saliente) por nodo,
    presupuesto, eliminación de subtours de la variante y, en F1–F3, los cortes de 2-ciclo.

    Objetivo: min −Σ P_i·y_i + ε·Σ t_ij·x_ij, ε = 1/(2·T_max), con P_i = pesos[i]
    (pesos=None ⇒ P_i = 1: c idéntico al de resolver_op).

    Por qué sigue siendo lexicográfico (máx Σ P·y y, entre esas, mín Σt) con P_i enteros:
    en toda solución factible 0 ≤ Σ t·x ≤ T_max (presupuesto), así que
    0 ≤ ε·Σ t·x ≤ 1/2. Si dos soluciones tienen distinto Σ P·y, como los P_i son enteros
    difieren en al menos 1, y el término de tiempo solo puede compensar a lo sumo 1/2 < 1:
    la de mayor Σ P·y tiene objetivo estrictamente menor. Con igual Σ P·y, decide ε·Σt.
    El gap relativo por defecto de HiGHS (1e-4·|obj|, |obj| ≤ 10·n + 1/2 ≈ 320) admite
    ≈ 0,03 ≪ 1/2, de modo que Σ P·y de la solución aceptada sí es el óptimo exacto.
    """
    if variante not in VARIANTES:
        raise ValueError(f"Variante desconocida {variante!r}; opciones: {VARIANTES}.")

    nodos_q = arcos_q = 0
    if variante != "F0":
        inst, nodos_q, arcos_q = preprocesar(inst, T_max)

    id_entrada = inst.id_entrada
    juegos_candidatos = inst.juegos_candidatos
    arcos_validos = inst.arcos_validos
    t = inst.t

    num_arcos = len(arcos_validos)
    num_juegos = len(juegos_candidatos)
    total_vars = num_arcos + 2 * num_juegos

    idx_x = {arco: k for k, arco in enumerate(arcos_validos)}
    idx_y = {juego: num_arcos + k for k, juego in enumerate(juegos_candidatos)}
    idx_aux = {juego: num_arcos + num_juegos + k for k, juego in enumerate(juegos_candidatos)}

    # Función objetivo lexicográfica (igual que resolver_op con P_i = 1)
    epsilon = 1.0 / (2.0 * T_max)
    c = np.zeros(total_vars)
    for arco in arcos_validos:
        c[idx_x[arco]] = epsilon * t[arco]
    for juego in juegos_candidatos:
        c[idx_y[juego]] = -1.0 if pesos is None else -float(pesos[juego])

    lb = np.zeros(total_vars)
    ub = np.ones(total_vars)
    integrality = np.ones(total_vars)

    # Variables auxiliares continuas: u ∈ [1, n] (F0–F2) o a ∈ [0, T_max] (F3)
    for juego in juegos_candidatos:
        if variante == "F3":
            lb[idx_aux[juego]] = 0.0
            ub[idx_aux[juego]] = float(T_max)
        else:
            lb[idx_aux[juego]] = 1.0
            ub[idx_aux[juego]] = float(num_juegos)
        integrality[idx_aux[juego]] = 0

    filas_A = []
    lhs_b = []
    rhs_b = []

    def agregar(fila, lo, hi):
        filas_A.append(fila)
        lhs_b.append(lo)
        rhs_b.append(hi)

    # 1a: salir de la entrada exactamente una vez
    fila = np.zeros(total_vars)
    for j in juegos_candidatos:
        if (id_entrada, j) in idx_x:
            fila[idx_x[id_entrada, j]] = 1.0
    agregar(fila, 1.0, 1.0)

    # 1b: llegar al sumidero virtual exactamente una vez
    fila = np.zeros(total_vars)
    for i in juegos_candidatos:
        if (i, DUMMY_SINK) in idx_x:
            fila[idx_x[i, DUMMY_SINK]] = 1.0
    agregar(fila, 1.0, 1.0)

    # 2: conservación de flujo y unicidad
    for m in juegos_candidatos:
        fila_in = np.zeros(total_vars)
        for i in [id_entrada] + juegos_candidatos:
            if (i, m) in idx_x:
                fila_in[idx_x[i, m]] = 1.0
        fila_in[idx_y[m]] = -1.0
        agregar(fila_in, 0.0, 0.0)

        fila_out = np.zeros(total_vars)
        for j in juegos_candidatos + [DUMMY_SINK]:
            if (m, j) in idx_x:
                fila_out[idx_x[m, j]] = 1.0
        fila_out[idx_y[m]] = -1.0
        agregar(fila_out, 0.0, 0.0)

    # 4: presupuesto de tiempo (se mantiene en todas las variantes)
    fila_tiempo = np.zeros(total_vars)
    for arco in arcos_validos:
        fila_tiempo[idx_x[arco]] = t[arco]
    agregar(fila_tiempo, -np.inf, float(T_max))

    # 5: eliminación de subtours
    if variante in ("F0", "F1"):
        _mtz_ordinal(agregar, total_vars, juegos_candidatos, idx_x, idx_aux, num_juegos)
    elif variante == "F2":
        _mtz_desrochers_laporte(agregar, total_vars, juegos_candidatos, idx_x, idx_aux, num_juegos)
    else:
        _mtz_tiempo(agregar, total_vars, inst, idx_x, idx_y, idx_aux, T_max)

    # Cortes de 2-ciclo x_ij + x_ji ≤ 1 (F1–F3)
    if variante != "F0":
        for a, i in enumerate(juegos_candidatos):
            for j in juegos_candidatos[a + 1:]:
                if (i, j) in idx_x and (j, i) in idx_x:
                    fila = np.zeros(total_vars)
                    fila[idx_x[i, j]] = 1.0
                    fila[idx_x[j, i]] = 1.0
                    agregar(fila, -np.inf, 1.0)

    return Modelo(
        variante=variante,
        inst_modelo=inst,
        c=c,
        integrality=integrality,
        lb=lb,
        ub=ub,
        A=np.array(filas_A),
        lhs=lhs_b,
        rhs=rhs_b,
        idx_x=idx_x,
        idx_y=idx_y,
        idx_aux=idx_aux,
        num_juegos=num_juegos,
        nodos_quitados=nodos_q,
        arcos_quitados=arcos_q,
    )


def _mtz_ordinal(agregar, total_vars, juegos, idx_x, idx_u, n):
    """MTZ de resolver_op: u_i − u_j + n·x_ij ≤ n − 1."""
    for i in juegos:
        for j in juegos:
            if i != j and (i, j) in idx_x:
                fila = np.zeros(total_vars)
                fila[idx_u[i]] = 1.0
                fila[idx_u[j]] = -1.0
                fila[idx_x[i, j]] = float(n)
                agregar(fila, -np.inf, float(n - 1))


def _mtz_desrochers_laporte(agregar, total_vars, juegos, idx_x, idx_u, n):
    """MTZ levantado (Desrochers–Laporte): u_i − u_j + n·x_ij + (n−2)·x_ji ≤ n − 1,
    u ∈ [1, n].

    Validez en una ruta factible con u = posición en el camino (los no visitados, libres):
      - x_ij = 1 (y x_ji = 0 por el corte de 2-ciclo): u_j ≥ u_i + 1, como en MTZ;
      - x_ji = 1: u_i ≤ u_j + 1, que junto a la fila (j,i) da u_i = u_j + 1, cierto;
      - ambos 0: u_i − u_j ≤ n − 1, redundante con u ∈ [1, n].
    Como (n−2)·x_ji ≥ 0, cada fila implica la MTZ ordinal: también elimina subtours. Si el
    arco (j,i) fue eliminado por el preprocesamiento, la fila queda como la MTZ ordinal.
    """
    for i in juegos:
        for j in juegos:
            if i != j and (i, j) in idx_x:
                fila = np.zeros(total_vars)
                fila[idx_u[i]] = 1.0
                fila[idx_u[j]] = -1.0
                fila[idx_x[i, j]] = float(n)
                if (j, i) in idx_x:
                    fila[idx_x[j, i]] = float(n - 2)
                agregar(fila, -np.inf, float(n - 1))


def _mtz_tiempo(agregar, total_vars, inst, idx_x, idx_y, idx_a, T_max):
    """MTZ por tiempo: a_i = minuto acumulado al terminar el juego i, a ∈ [0, T_max].

      a_j ≥ t[e,j]·x_ej
      a_j ≥ a_i + t_ij − M_ij·(1 − x_ij),  M_ij = T_max + t_ij
      a_i ≤ T_max·y_i

    Validez: con a = acumulado de la ruta (0 en los no visitados) se cumplen las tres: si
    x_ij = 0 la segunda queda a_j ≥ a_i − T_max, cierta pues a_i ≤ T_max y a_j ≥ 0; y el
    acumulado no supera T_max por el presupuesto. Elimina subtours: t_ij ≥ 3 > 0, así que
    en un ciclo de arcos activos a crecería estrictamente al dar la vuelta.
    """
    e = inst.id_entrada
    juegos = inst.juegos_candidatos
    t = inst.t

    for j in juegos:
        if (e, j) in idx_x:
            fila = np.zeros(total_vars)
            fila[idx_a[j]] = 1.0
            fila[idx_x[e, j]] = -float(t[e, j])
            agregar(fila, 0.0, np.inf)

    for i in juegos:
        for j in juegos:
            if i != j and (i, j) in idx_x:
                M = float(T_max) + float(t[i, j])
                fila = np.zeros(total_vars)
                fila[idx_a[j]] = 1.0
                fila[idx_a[i]] = -1.0
                fila[idx_x[i, j]] = -M
                agregar(fila, float(t[i, j]) - M, np.inf)

    for i in juegos:
        fila = np.zeros(total_vars)
        fila[idx_a[i]] = 1.0
        fila[idx_y[i]] = -float(T_max)
        agregar(fila, -np.inf, 0.0)


# ---------------------------------------------------------------------------
# Resolución
# ---------------------------------------------------------------------------
@dataclass
class ResultadoVariante:
    """Adaptador con la interfaz de ResultadoOP (`res`, `success`, `total_juegos`) más
    `sol`: los valores de x sobre `inst.arcos_validos` ORIGINAL (0 en arcos eliminados por
    puntaje 0 o por el preprocesamiento), de modo que `reconstruir_itinerario(inst, r.sol)`
    funciona igual que con resolver_op.

    `res` y `modelo` son None cuando no se llamó al solver (`sin_tiempo`, `sin_candidatas`).
    `pesos` es el dict de puntajes usado (None ⇒ P_i = 1).
    """

    variante: str
    res: object
    modelo: Modelo
    sol: object
    segundos_milp: float
    pesos: dict = None
    estado_previo: str = None  # "sin_tiempo" / "sin_candidatas" (sin solver)
    time_limit: float = None

    @property
    def estado(self):
        """optimo | limite | limite_sin_solucion | sin_tiempo | sin_candidatas |
        infactible | otro."""
        if self.estado_previo is not None:
            return self.estado_previo
        status = self.res.status
        if status == 0:
            return "optimo"
        if status == 1:
            return "limite" if self.tiene_solucion else "limite_sin_solucion"
        if status == 2:
            return "infactible"
        return "otro"

    @property
    def success(self):
        return self.res is not None and bool(self.res.success)

    @property
    def tiene_solucion(self):
        return self.res is not None and getattr(self.res, "x", None) is not None

    @property
    def optimo_verificado(self):
        """El solver terminó con status óptimo (gap ≤ tolerancia por defecto de HiGHS)."""
        return self.res is not None and self.res.status == 0

    @property
    def mip_gap(self):
        return None if self.res is None else getattr(self.res, "mip_gap", None)

    @property
    def cota_dual(self):
        """Cota dual del objetivo (minimización): −cota_dual acota Σ P·y desde arriba."""
        return None if self.res is None else getattr(self.res, "mip_dual_bound", None)

    def _y_redondeado(self):
        if not self.tiene_solucion:
            return {}
        return {j: int(round(self.res.x[k])) for j, k in self.modelo.idx_y.items()}

    @property
    def total_juegos(self):
        return sum(self._y_redondeado().values())

    @property
    def puntaje_total(self):
        """Σ P_i·y_i de la solución (con P_i = 1 si no hay puntajes)."""
        y = self._y_redondeado()
        if self.pesos is None:
            return sum(y.values())
        return sum(int(self.pesos[j]) * v for j, v in y.items())

    @property
    def n_vars(self):
        return 0 if self.modelo is None else int(self.modelo.A.shape[1])

    @property
    def n_filas(self):
        return 0 if self.modelo is None else int(self.modelo.A.shape[0])


def resolver_op_variante(inst: Instancia, T_max, variante, puntajes=None, time_limit=None):
    """Arma la variante y la resuelve con la misma llamada a milp que resolver_op.

    - `puntajes`: dict id → int en [0, 10] para cada candidata (None ⇒ P_i = 1, con lo que
      F0 es idéntica a resolver_op). Las de puntaje 0 se quitan antes de armar el modelo.
    - `time_limit`: segundos para HiGHS (options={"time_limit": T}); None ⇒ milp sin
      opciones, exactamente como resolver_op.
    - "Nada cabe" se detecta antes del solver en todas las variantes → estado `sin_tiempo`;
      si todos los puntajes son 0 → `sin_candidatas`.
    """
    if variante not in VARIANTES:
        raise ValueError(f"Variante desconocida {variante!r}; opciones: {VARIANTES}.")

    inst_modelo = inst
    if puntajes is not None:
        validar_puntajes(inst, puntajes)
        inst_modelo = filtrar_por_puntaje(inst, puntajes)

    def sin_solver(estado):
        return ResultadoVariante(
            variante=variante, res=None, modelo=None, sol=None, segundos_milp=0.0,
            pesos=puntajes, estado_previo=estado, time_limit=time_limit,
        )

    if not inst_modelo.juegos_candidatos:
        return sin_solver("sin_candidatas")
    if nada_cabe(inst_modelo, T_max):
        return sin_solver("sin_tiempo")

    modelo = armar_modelo(inst_modelo, T_max, variante, pesos=puntajes)

    restricciones = LinearConstraint(modelo.A, modelo.lhs, modelo.rhs)
    cotas = Bounds(modelo.lb, modelo.ub)
    inicio = time.perf_counter()
    if time_limit is None:
        resultado = milp(
            c=modelo.c, integrality=modelo.integrality, bounds=cotas, constraints=restricciones
        )
    else:
        resultado = milp(
            c=modelo.c, integrality=modelo.integrality, bounds=cotas, constraints=restricciones,
            options={"time_limit": float(time_limit)},
        )
    segundos = time.perf_counter() - inicio

    sol = None
    if getattr(resultado, "x", None) is not None:
        idx_original = {arco: k for k, arco in enumerate(inst.arcos_validos)}
        sol = np.zeros(len(inst.arcos_validos))
        for arco, k in modelo.idx_x.items():
            sol[idx_original[arco]] = resultado.x[k]

    return ResultadoVariante(
        variante=variante, res=resultado, modelo=modelo, sol=sol, segundos_milp=segundos,
        pesos=puntajes, time_limit=time_limit,
    )


def tolerancia_min(objetivo, T_max, rel_gap=MIP_REL_GAP_HIGHS):
    """Minutos en que puede diferir Σt·x de una solución aceptada por HiGHS respecto del
    óptimo: el gap relativo admite rel_gap·|obj| en el objetivo y cada minuto vale ε.

    Con |obj| ≤ 10·nº de candidatas (≈ 320 con puntajes; ≈ 32 con P_i = 1) el gap es
    ≤ 0,03 ≪ 1/2, así que Σ P·y sí es exacto: solo el desempate por tiempo queda sujeto a
    esta tolerancia.
    """
    epsilon = 1.0 / (2.0 * T_max)
    return rel_gap * max(abs(objetivo), 1.0) / epsilon
