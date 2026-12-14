import networkx as nx
import numpy as np
import psycopg2
from scipy.optimize import Bounds, LinearConstraint, milp

DURACION_ESTANDAR_JUEGO = 3  # Minutos estándar arriba de cada atracción
FIN_VIRTUAL = "FIN_VIRTUAL"

def obtener_datos_parque(fecha_visita):
    """Etapa 1: Extrae atracciones, filas del día y senderos adyacentes desde PostgreSQL."""
    with psycopg2.connect(
        dbname="parque_atracciones",
        user="usuario",
        password="usuario",
        host="localhost",
        port="5432",
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.id, a.nombre, a.entityType, COALESCE(te.tiempo_espera_minutos, 0)
                FROM atracciones a
                LEFT JOIN tiempos_espera te
                    ON a.id = te.atraccion_id AND te.dia = %s
                """,
                (fecha_visita,),
            )
            atracciones = cur.fetchall()

            cur.execute(
                "SELECT atraccion_1_id, atraccion_2_id, tiempo_recorrer FROM conexiones_parques"
            )
            conexiones = cur.fetchall()

    return atracciones, conexiones


def calcular_distancias_peatonales(conexiones):
    """Etapa 2: Construye el grafo peatonal y calcula caminatas mínimas entre todo par (Dijkstra)."""
    grafo_peatonal = nx.Graph()
    for origen, destino, minutos_caminata in conexiones:
        grafo_peatonal.add_edge(origen, destino, weight=minutos_caminata)

    distancias = dict(nx.all_pairs_dijkstra_path_length(grafo_peatonal))
    return grafo_peatonal, distancias


def construir_red_op(id_entrada, juegos, dist_caminata, tiempos_espera):
    """
    Etapa 3: Construye el grafo dirigido del OP.
    Peso de cada arco (i, j) = caminata(i -> j) + espera(j) + duracion(j).
    """
    # Arco de seguridad Entrada -> Fin Virtual (costo 0) por si T_max no alcanza para ningún juego
    costos_arco = {(id_entrada, FIN_VIRTUAL): 0}

    for h in juegos:
        # 1. Desde la entrada hacia el juego h
        costos_arco[(id_entrada, h)] = (
            dist_caminata[id_entrada][h] + tiempos_espera[h] + DURACION_ESTANDAR_JUEGO
        )
        # 2. Desde el juego h hacia el fin virtual (costo 0: camino abierto)
        costos_arco[(h, FIN_VIRTUAL)] = 0

        # 3. Desde el juego h hacia cualquier otro juego j alcanzable
        for j in juegos:
            if h != j and j in dist_caminata.get(h, {}):
                costos_arco[(h, j)] = (
                    dist_caminata[h][j] + tiempos_espera[j] + DURACION_ESTANDAR_JUEGO
                )

    return costos_arco

def resolver_milp_op(id_entrada, juegos, costos_arco, puntajes, tiempo_max):
    """Etapa 4: Formula y resuelve exactamente el Orienteering Problem usando SciPy/HiGHS."""
    arcos = list(costos_arco.keys())
    num_arcos = len(arcos)
    num_juegos = len(juegos)
    total_vars = num_arcos + 2 * num_juegos

    # Traductor de nombres a posiciones del vector plano z = [x_ij ..., y_i ..., u_i ...]
    idx_x = {arco: k for k, arco in enumerate(arcos)}
    idx_y = {juego: num_arcos + k for k, juego in enumerate(juegos)}
    idx_u = {juego: num_arcos + num_juegos + k for k, juego in enumerate(juegos)}

    # --- FUNCIÓN OBJETIVO ---
    # SciPy siempre MINIMIZA, por eso invertimos el signo de Z:
    # min -sum(P_i * y_i) + epsilon * sum(t_ij * x_ij)
    epsilon = 1.0 / (2.0 * tiempo_max)
    c = np.zeros(total_vars) # Vector de la función objetivo
    for arco, costo_tiempo in costos_arco.items():
        c[idx_x[arco]] = epsilon * costo_tiempo
    for juego in juegos:
        c[idx_y[juego]] = -float(puntajes[juego])

    # --- DOMINIOS DE VARIABLES ---
    # Por defecto todas son binarias en {0, 1} (x_ij e y_i). Ninguna y_i es obligatoria.
    lb = np.zeros(total_vars)
    ub = np.ones(total_vars)
    integrality = np.ones(total_vars)  # 1 = entera, 0 = continua

    # Excepción: variables auxiliares de orden MTZ (u_i) son continuas en [1, |A|]
    for juego in juegos:
        lb[idx_u[juego]] = 1.0
        ub[idx_u[juego]] = float(num_juegos)
        integrality[idx_u[juego]] = 0

    # --- RESTRICCIONES (formato matricial: minimo <= A * z <= maximo) ---
    filas_A, lhs_b, rhs_b = [], [], []
    # ==============================================================================
    #
    #  lhs_b          Matriz A (filas_A)            Vector z       rhs_b
    # (minimo)   (coeficientes de cada regla)      (variables)    (maximo)
    #
    #  +---+     +---------------------------+      +-------+      +---+
    #  | 1 |     |  1   1   0   0   0   0    | R1   | x_0,1 |      | 1 |
    #  | 0 | <=  |  1   0   1  -1   0   0    | R2   | x_0,2 |  <=  | 0 |
    #  |...|     | ... ... ... ... ... ...   |      | x_2,1 |      |...|
    #  +---+     +---------------------------+      |  y_1  |      +---+
    #                                               |  y_2  |
    #                                               |  u_1  |
    #                                               +-------+
    #
    # ------------------------------------------------------------------------------
    # ZOOM A UNA SOLA FILA (Ej: llegar al Juego 1 -> x_0,1 + x_2,1 - y_1 = 0)
    # ------------------------------------------------------------------------------
    #
    # Indices:        [ 0 ]   [ 1 ]   [ 2 ]   [ 3 ]   [ 4 ]   [ 5 ]
    # Variables (z):  x_0,1   x_0,2   x_2,1    y_1     y_2     u_1
    #                +-------+-------+-------+-------+-------+-------+
    # Fila de A:     |   1   |   0   |   1   |  -1   |   0   |   0   |
    #                +-------+-------+-------+-------+-------+-------+
    #                    |       |       |       |       |       |
    #                    v       v       v       v       v       v
    #
    # Producto:      1*x_0,1 + 0*x_0,2 + 1*x_2,1 - 1*y_1 + 0*y_2 + 0*u_1
    #
    # Ecuacion final:     0.0  <=  x_0,1 + x_2,1 - y_1  <=  0.0
    #                    (lhs_b)                           (rhs_b)
    # ==============================================================================
    def agregar_restriccion(terminos, minimo, maximo):
        """Agrega una ecuación lineal a partir de un dict {indice_variable: coeficiente}."""
        fila = np.zeros(total_vars)        # 1. Crea una fila llena de ceros (una casilla por cada variable)
        for indice, coef in terminos.items():  # 2. Recorre solo las variables que participan en esta ecuación
            fila[indice] = coef            # 3. Coloca su coeficiente en la posición exacta de esa variable
        filas_A.append(fila)               # 4. Guarda la fila lista en la matriz A
        lhs_b.append(minimo)               # 5. Guarda su límite inferior
        rhs_b.append(maximo)               # 6. Guarda su límite superior

    # Restricción 1a: Salir de la entrada exactamente 1 vez (incluye arco directo a FIN_VIRTUAL)
    salidas_entrada = {
        idx_x[(id_entrada, j)]: 1.0
        for j in juegos + [FIN_VIRTUAL]
        if (id_entrada, j) in idx_x
    }
    agregar_restriccion(salidas_entrada, 1.0, 1.0)

    # Restricción 1b: Llegar al fin virtual exactamente 1 vez
    llegadas_fin = {
        idx_x[(i, FIN_VIRTUAL)]: 1.0
        for i in [id_entrada] + juegos
        if (i, FIN_VIRTUAL) in idx_x
    }
    agregar_restriccion(llegadas_fin, 1.0, 1.0)

    # Restricción 2: Conservación de flujo y unicidad (sum x_im = y_m y sum x_mj = y_m)
    for m in juegos:
        entrantes = {
            idx_x[(i, m)]: 1.0 for i in [id_entrada] + juegos if (i, m) in idx_x
        }
        entrantes[idx_y[m]] = -1.0
        agregar_restriccion(entrantes, 0.0, 0.0)

        salientes = {
            idx_x[(m, j)]: 1.0 for j in juegos + [FIN_VIRTUAL] if (m, j) in idx_x
        }
        salientes[idx_y[m]] = -1.0
        agregar_restriccion(salientes, 0.0, 0.0)

    # Restricción 3: Presupuesto máximo de tiempo (sum t_ij * x_ij <= T_max)
    terminos_tiempo = {idx_x[arco]: costo for arco, costo in costos_arco.items()}
    agregar_restriccion(terminos_tiempo, -np.inf, float(tiempo_max))

    # Restricción 4: Eliminación de subtours MTZ (u_i - u_j + |A|*x_ij <= |A| - 1)
    for i in juegos:
        for j in juegos:
            if i != j and (i, j) in idx_x:
                agregar_restriccion(
                    {
                        idx_u[i]: 1.0,
                        idx_u[j]: -1.0,
                        idx_x[(i, j)]: float(num_juegos),
                    },
                    -np.inf,
                    float(num_juegos - 1),
                )

    resultado = milp(
        c=c,
        integrality=integrality,
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(np.array(filas_A), lhs_b, rhs_b),
    )
    return resultado, idx_x, idx_y


def resolver_recorrido_disney(
    fecha_visita,
    tiempo_max_minutos,
    id_entrada="0d9296c0-a76c-4578-b0f9-2ff4b4e385b5",
    puntajes_interes=None,
    perfil_filtro=None,
):
    """Función principal: coordina las 5 etapas y muestra el itinerario óptimo."""
    puntajes_interes = puntajes_interes or {}

    if tiempo_max_minutos <= 0:
        print("El tiempo disponible debe ser mayor a 0 minutos.")
        return

    try:
        rows_atracciones, rows_conexiones = obtener_datos_parque(fecha_visita)
    except Exception as e:
        print(f"Error al conectar o consultar PostgreSQL: {e}")
        return

    grafo_peatonal, dist_caminata = calcular_distancias_peatonales(rows_conexiones)
    if id_entrada not in grafo_peatonal:
        print(f"Error: El id_entrada '{id_entrada}' no tiene conexiones en la base de datos.")
        return

    # Armar catálogo de atracciones candidatas (todo el parque entra con puntaje base 1)
    nombres, tiempos_espera, puntajes = {}, {}, {}
    juegos_candidatos = []

    for id_atr, nombre, tipo, espera in rows_atracciones:
        nombres[id_atr] = nombre
        tiempos_espera[id_atr] = espera

        if id_atr == id_entrada or id_atr not in dist_caminata.get(id_entrada, {}):
            continue

        if perfil_filtro is None or tipo == perfil_filtro:
            puntaje = int(puntajes_interes.get(id_atr, 1))
            # Si el usuario explícitamente asigna 0, se omite; todo el resto entra con puntaje >= 1
            if puntaje > 0:
                juegos_candidatos.append(id_atr)
                puntajes[id_atr] = puntaje

    if not juegos_candidatos:
        print("No hay atracciones candidatas conectadas para evaluar.")
        return

    costos_arco = construir_red_op(id_entrada, juegos_candidatos, dist_caminata, tiempos_espera)
    resultado, idx_x, idx_y = resolver_milp_op(
        id_entrada, juegos_candidatos, costos_arco, puntajes, tiempo_max_minutos
    )

    if not resultado.success:
        print(f"No se encontró solución factible: {resultado.message}")
        return

    # Etapa 5: Reconstrucción del itinerario siguiendo los arcos activos (x_ij > 0.5)
    sol = resultado.x
    arcos_activos = {i: j for (i, j), k in idx_x.items() if sol[k] > 0.5}

    nodo_actual = id_entrada
    paso = 1
    tiempo_acumulado = 0
    puntaje_total = 0

    print(f"\n=== ITINERARIO ÓPTIMO ({fecha_visita}) | Límite: {tiempo_max_minutos} min ===")
    print(f"Punto de Partida: {nombres.get(id_entrada, id_entrada)}")

    while nodo_actual in arcos_activos:
        siguiente = arcos_activos[nodo_actual]
        if siguiente == FIN_VIRTUAL:
            break

        caminata = dist_caminata[nodo_actual][siguiente]
        espera = tiempos_espera[siguiente]
        tiempo_tramo = caminata + espera + DURACION_ESTANDAR_JUEGO
        tiempo_acumulado += tiempo_tramo
        puntaje_total += puntajes[siguiente]

        print(f"\n{paso}. Ir a: {nombres[siguiente]} (Interés: {puntajes[siguiente]})")
        print(f"   - Caminata: {caminata} min | Fila: {espera} min | Juego: {DURACION_ESTANDAR_JUEGO} min")
        print(f"   - Tiempo acumulado: {tiempo_acumulado} min")

        nodo_actual = siguiente
        paso += 1

    total_juegos = int(round(sum(sol[idx_y[i]] for i in juegos_candidatos)))
    print("\n" + "=" * 55)
    print(f"Total atracciones disfrutadas: {total_juegos}")
    print(f"Puntaje total de interés obtenido: {puntaje_total}")
    print(f"Tiempo total utilizado: {tiempo_acumulado} / {tiempo_max_minutos} min")


if __name__ == "__main__":
    resolver_recorrido_disney(
        fecha_visita="2026-11-01",
        tiempo_max_minutos=180,
        id_entrada="0d9296c0-a76c-4578-b0f9-2ff4b4e385b5",
        atracciones_prioritarias=[],
        perfil_filtro=None,
    )