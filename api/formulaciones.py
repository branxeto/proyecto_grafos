"""EXPERIMENTO: formulaciones equivalentes del OP libre (F0–F3) para comparar rendimiento.

No reemplaza a api/optimizador.py (invariante 1 de CLAUDE.md): `resolver_op` y
`construir_instancia` quedan intactos y este módulo solo los usa como referencia. Todas las
variantes resuelven el MISMO problema (mismo conjunto de rutas factibles, mismo óptimo de
Σy) con la misma función objetivo lexicográfica (min −Σy + ε·Σt·x, ε = 1/(2·T_max)) y la
misma llamada a scipy.optimize.milp, sin opciones (ni time_limit ni mip_rel_gap explícitos).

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

    holgura = 1e-9  # evita descartar por ruido de coma flotante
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


def armar_modelo(inst: Instancia, T_max, variante):
    """Arma c, cotas, integralidad y A·z ∈ [lhs, rhs] de la variante pedida.

    Orden de filas (idéntico a resolver_op en F0): 1a, 1b, (entrante, saliente) por nodo,
    presupuesto, eliminación de subtours de la variante y, en F1–F3, los cortes de 2-ciclo.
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

    # Función objetivo lexicográfica (igual que resolver_op)
    epsilon = 1.0 / (2.0 * T_max)
    c = np.zeros(total_vars)
    for arco in arcos_validos:
        c[idx_x[arco]] = epsilon * t[arco]
    for juego in juegos_candidatos:
        c[idx_y[juego]] = -1.0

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
    `sol`: los valores de x sobre `inst.arcos_validos` ORIGINAL (0 en arcos eliminados), de
    modo que `reconstruir_itinerario(inst, r.sol)` funciona igual que con resolver_op."""

    variante: str
    res: object
    modelo: Modelo
    sol: object
    segundos_milp: float

    @property
    def success(self):
        return bool(self.res.success)

    @property
    def total_juegos(self):
        return int(round(sum(self.res.x[k] for k in self.modelo.idx_y.values())))

    @property
    def n_vars(self):
        return int(self.modelo.A.shape[1])

    @property
    def n_filas(self):
        return int(self.modelo.A.shape[0])


def resolver_op_variante(inst: Instancia, T_max, variante):
    """Arma la variante y la resuelve con la misma llamada a milp que resolver_op."""
    modelo = armar_modelo(inst, T_max, variante)

    restricciones = LinearConstraint(modelo.A, modelo.lhs, modelo.rhs)
    cotas = Bounds(modelo.lb, modelo.ub)
    inicio = time.perf_counter()
    resultado = milp(
        c=modelo.c, integrality=modelo.integrality, bounds=cotas, constraints=restricciones
    )
    segundos = time.perf_counter() - inicio

    sol = None
    if getattr(resultado, "x", None) is not None:
        idx_original = {arco: k for k, arco in enumerate(inst.arcos_validos)}
        sol = np.zeros(len(inst.arcos_validos))
        for arco, k in modelo.idx_x.items():
            sol[idx_original[arco]] = resultado.x[k]

    return ResultadoVariante(
        variante=variante, res=resultado, modelo=modelo, sol=sol, segundos_milp=segundos
    )


def tolerancia_min(objetivo, T_max, rel_gap=MIP_REL_GAP_HIGHS):
    """Minutos en que puede diferir Σt·x de una solución aceptada por HiGHS respecto del
    óptimo: el gap relativo admite rel_gap·|obj| en el objetivo y cada minuto vale ε.

    Con |obj| ≤ nº de candidatas (≈ 32) el gap es < 0,01 ≪ 1/2, así que Σy (n_visitadas)
    sí es exacto: solo el desempate por tiempo queda sujeto a esta tolerancia.
    """
    epsilon = 1.0 / (2.0 * T_max)
    return rel_gap * max(abs(objetivo), 1.0) / epsilon
