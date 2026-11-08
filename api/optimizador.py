"""Formulación exacta del Orienteering Problem (MILP, SciPy/HiGHS) con eliminación de
subtours MTZ.

El contenido de este módulo se MOVIÓ desde main.py sin cambiar el modelo: mismas variables
(x, y, u), misma función objetivo (min −Σy + ε·Σt·x con ε = 1/(2·T_max)), mismas
restricciones 1a, 1b, 2, 3, 4 y 5, mismo t_ij = d_walk + espera_j + 3, mismo DUMMY_SINK con
costo 0, mismas cotas e integralidad y la misma llamada a scipy.optimize.milp sin opciones
nuevas. Invariante 1 de CLAUDE.md: no modificar la formulación.
"""
import functools
from dataclasses import dataclass

import networkx as nx
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from api.config import DURACION_ESTANDAR_JUEGO, ID_ENTRADA

DUMMY_SINK = "FIN_VIRTUAL"


class EntradaSinConexiones(Exception):
    """El id_entrada pedido no es nodo del grafo peatonal."""

    def __init__(self, id_entrada):
        super().__init__(id_entrada)
        self.id_entrada = id_entrada


class SinCandidatos(Exception):
    """No quedó ninguna atracción candidata alcanzable que evaluar."""


@dataclass
class Instancia:
    """Red del OP ya construida para una fecha y un conjunto de candidatos."""

    id_entrada: str
    grafo: nx.Graph
    dist_caminata: dict
    tiempos_espera: dict
    nombres: dict
    juegos_candidatos: list
    arcos_validos: list
    t: dict


@dataclass
class ResultadoOP:
    """Salida cruda del solver más los índices de variables usados para leerla."""

    res: object
    idx_x: dict
    idx_y: dict
    idx_u: dict
    num_juegos: int

    @property
    def success(self):
        return bool(self.res.success)

    @property
    def total_juegos(self):
        """Nº de atracciones visitadas (Σ y_i), igual que el pie de main.py."""
        return int(round(sum(self.res.x[k] for k in self.idx_y.values())))


@functools.lru_cache(maxsize=4)
def _grafo_y_distancias(clave_conexiones):
    """Grafo peatonal y matriz de caminos más cortos (Dijkstra all-pairs), cacheados por
    proceso: el grafo no depende de la fecha, así que basta calcularlo una vez.

    `clave_conexiones` es la tupla de filas (u, v, tiempo). Las estructuras devueltas se
    comparten entre llamadas: tratar como solo lectura.
    """
    G_caminos = nx.Graph()
    for u, v, tiempo in clave_conexiones:
        G_caminos.add_edge(u, v, weight=tiempo)

    # Matriz de caminos más cortos entre todo par de atracciones (Dijkstra)
    dist_caminata = dict(nx.all_pairs_dijkstra_path_length(G_caminos))
    return G_caminos, dist_caminata


def construir_instancia(
    rows_atracciones,
    rows_conexiones,
    id_entrada=ID_ENTRADA,
    candidatos=None,
    perfil_filtro=None,
    prioritarias=(),
):
    """Construye la red del OP.

    - `candidatos=None`: réplica exacta de la selección de candidatos de main.py (filtro por
      `perfil_filtro`, descarte de nodos inalcanzables desde la entrada y añadido de
      `prioritarias`).
    - `candidatos` entregado: `juegos_candidatos` es esa lista, en ese orden, sin la entrada
      y sin los inalcanzables.
    """
    # ==========================================
    # 2. CONSTRUCCIÓN DEL GRAFO PEATONAL
    # ==========================================
    G_caminos, dist_caminata = _grafo_y_distancias(tuple(rows_conexiones))

    # Respaldo automático si se pasó el otro ID de Main Street Station
    if id_entrada not in G_caminos:
        id_alternativo = "0d9296c0-a76c-4578-b0f9-2ff4b4e385b5"
        if id_alternativo in G_caminos:
            id_entrada = id_alternativo
        else:
            raise EntradaSinConexiones(id_entrada)

    tiempos_espera = {}
    nombres = {}
    juegos_candidatos = []

    if candidatos is None:
        for id_atr, nombre, tipo, espera in rows_atracciones:
            nombres[id_atr] = nombre
            tiempos_espera[id_atr] = espera
            if id_atr == id_entrada:
                continue

            # Solo considerar atracciones alcanzables desde la entrada
            if id_atr not in dist_caminata.get(id_entrada, {}):
                continue

            if perfil_filtro is None or tipo == perfil_filtro:
                juegos_candidatos.append(id_atr)

        for p in prioritarias:
            if p != id_entrada and p not in juegos_candidatos and p in dist_caminata.get(id_entrada, {}):
                juegos_candidatos.append(p)
    else:
        for id_atr, nombre, tipo, espera in rows_atracciones:
            nombres[id_atr] = nombre
            tiempos_espera[id_atr] = espera

        for c in candidatos:
            if c != id_entrada and c not in juegos_candidatos and c in dist_caminata.get(id_entrada, {}):
                juegos_candidatos.append(c)

    if not juegos_candidatos:
        raise SinCandidatos()

    # ==========================================
    # 3. CONSTRUCCIÓN DE LA RED DEL OP
    # ==========================================
    arcos_validos = []
    t = {}

    # 1) Arcos: Entrada -> Juego candidato
    for j in juegos_candidatos:
        caminata = dist_caminata[id_entrada][j]
        arcos_validos.append((id_entrada, j))
        t[id_entrada, j] = caminata + tiempos_espera.get(j, 0) + DURACION_ESTANDAR_JUEGO

    # 2) Arcos: Juego -> Fin Virtual (costo 0) y Juego i -> Juego j
    for i in juegos_candidatos:
        arcos_validos.append((i, DUMMY_SINK))
        t[i, DUMMY_SINK] = 0

        for j in juegos_candidatos:
            if i != j and j in dist_caminata.get(i, {}):
                caminata = dist_caminata[i][j]
                arcos_validos.append((i, j))
                t[i, j] = caminata + tiempos_espera.get(j, 0) + DURACION_ESTANDAR_JUEGO

    return Instancia(
        id_entrada=id_entrada,
        grafo=G_caminos,
        dist_caminata=dist_caminata,
        tiempos_espera=tiempos_espera,
        nombres=nombres,
        juegos_candidatos=juegos_candidatos,
        arcos_validos=arcos_validos,
        t=t,
    )


def resolver_op(inst, tiempo_max_minutos, obligatorias=()):
    """Resuelve el MILP del OP sobre `inst`. `obligatorias` fuerza y_p = 1 (restricción 3)."""
    id_entrada = inst.id_entrada
    juegos_candidatos = inst.juegos_candidatos
    arcos_validos = inst.arcos_validos
    t = inst.t

    # ==========================================
    # 4. FORMULACIÓN EXACTA MILP (SciPy / HiGHS)
    # ==========================================
    num_arcos = len(arcos_validos)
    num_juegos = len(juegos_candidatos)
    total_vars = num_arcos + 2 * num_juegos

    # Índices de variables en el vector de decisión z = [x_ij ..., y_i ..., u_i ...]
    idx_x = {arco: k for k, arco in enumerate(arcos_validos)}
    idx_y = {juego: num_arcos + k for k, juego in enumerate(juegos_candidatos)}
    idx_u = {juego: num_arcos + num_juegos + k for k, juego in enumerate(juegos_candidatos)}

    # Función Objetivo:
    # Maximizar sum(y_i) - epsilon * sum(t_ij * x_ij)
    # Equivalente en minimización: Minimizar -sum(y_i) + epsilon * sum(t_ij * x_ij)
    epsilon = 1.0 / (2.0 * tiempo_max_minutos)
    c = np.zeros(total_vars)

    for arco in arcos_validos:
        c[idx_x[arco]] = epsilon * t[arco]
    for juego in juegos_candidatos:
        c[idx_y[juego]] = -1.0

    # Cotas y tipos de variables (1 = entera/binaria, 0 = continua)
    lb = np.zeros(total_vars)
    ub = np.ones(total_vars)
    integrality = np.ones(total_vars)

    # Restricción 3: Visitas obligatorias para atracciones prioritarias (y_p = 1)
    for p in obligatorias:
        if p in idx_y:
            lb[idx_y[p]] = 1.0
            ub[idx_y[p]] = 1.0

    # Variables MTZ u_i in [1, num_juegos]
    for juego in juegos_candidatos:
        lb[idx_u[juego]] = 1.0
        ub[idx_u[juego]] = float(num_juegos)
        integrality[idx_u[juego]] = 0

    filas_A = []
    lhs_b = []
    rhs_b = []

    # Restricción 1a: Salir de la entrada física exactamente una vez
    fila = np.zeros(total_vars)
    for j in juegos_candidatos:
        if (id_entrada, j) in idx_x:
            fila[idx_x[id_entrada, j]] = 1.0
    filas_A.append(fila)
    lhs_b.append(1.0)
    rhs_b.append(1.0)

    # Restricción 1b: Llegar al sumidero virtual exactamente una vez
    fila = np.zeros(total_vars)
    for i in juegos_candidatos:
        if (i, DUMMY_SINK) in idx_x:
            fila[idx_x[i, DUMMY_SINK]] = 1.0
    filas_A.append(fila)
    lhs_b.append(1.0)
    rhs_b.append(1.0)

    # Restricción 2: Conservación de flujo y unicidad (sum_i x_im - y_m = 0 y sum_j x_mj - y_m = 0)
    for m in juegos_candidatos:
        # Flujo entrante
        fila_in = np.zeros(total_vars)
        for i in [id_entrada] + juegos_candidatos:
            if (i, m) in idx_x:
                fila_in[idx_x[i, m]] = 1.0
        fila_in[idx_y[m]] = -1.0
        filas_A.append(fila_in)
        lhs_b.append(0.0)
        rhs_b.append(0.0)

        # Flujo saliente
        fila_out = np.zeros(total_vars)
        for j in juegos_candidatos + [DUMMY_SINK]:
            if (m, j) in idx_x:
                fila_out[idx_x[m, j]] = 1.0
        fila_out[idx_y[m]] = -1.0
        filas_A.append(fila_out)
        lhs_b.append(0.0)
        rhs_b.append(0.0)

    # Restricción 4: Presupuesto máximo de tiempo (sum t_ij * x_ij <= T_max)
    fila_tiempo = np.zeros(total_vars)
    for arco in arcos_validos:
        fila_tiempo[idx_x[arco]] = t[arco]
    filas_A.append(fila_tiempo)
    lhs_b.append(-np.inf)
    rhs_b.append(float(tiempo_max_minutos))

    # Restricción 5: Eliminación de subtours MTZ (u_i - u_j + |A|*x_ij <= |A| - 1)
    for i in juegos_candidatos:
        for j in juegos_candidatos:
            if i != j and (i, j) in idx_x:
                fila_mtz = np.zeros(total_vars)
                fila_mtz[idx_u[i]] = 1.0
                fila_mtz[idx_u[j]] = -1.0
                fila_mtz[idx_x[i, j]] = float(num_juegos)
                filas_A.append(fila_mtz)
                lhs_b.append(-np.inf)
                rhs_b.append(float(num_juegos - 1))

    # Resolver con el motor Branch-and-Cut HiGHS de SciPy
    A_matrix = np.array(filas_A)
    restricciones = LinearConstraint(A_matrix, lhs_b, rhs_b)
    cotas = Bounds(lb, ub)

    resultado = milp(c=c, integrality=integrality, bounds=cotas, constraints=restricciones)

    return ResultadoOP(
        res=resultado,
        idx_x=idx_x,
        idx_y=idx_y,
        idx_u=idx_u,
        num_juegos=num_juegos,
    )


def reconstruir_itinerario(inst, sol):
    """Recorre los arcos activos desde la entrada y devuelve los pasos del itinerario.

    Mismo recorrido que main.py: {id, nombre, desde_id, caminata_min, espera_min,
    duracion_min, acumulado_min}. Las horas de reloj se calculan en api/planificador.py.
    """
    id_entrada = inst.id_entrada
    idx_x = {arco: k for k, arco in enumerate(inst.arcos_validos)}
    arcos_activos = {
        i: j for (i, j) in inst.arcos_validos if sol[idx_x[i, j]] > 0.5
    }

    pasos = []
    nodo_actual = id_entrada
    tiempo_acumulado = 0

    while nodo_actual in arcos_activos:
        siguiente = arcos_activos[nodo_actual]
        if siguiente == DUMMY_SINK:
            break

        caminata = inst.dist_caminata[nodo_actual][siguiente]
        espera = inst.tiempos_espera.get(siguiente, 0)
        duracion = DURACION_ESTANDAR_JUEGO
        tiempo_acumulado += caminata + espera + duracion

        pasos.append(
            {
                "id": siguiente,
                "nombre": inst.nombres.get(siguiente, siguiente),
                "desde_id": nodo_actual,
                "caminata_min": caminata,
                "espera_min": espera,
                "duracion_min": duracion,
                "acumulado_min": tiempo_acumulado,
            }
        )

        nodo_actual = siguiente

    return pasos
