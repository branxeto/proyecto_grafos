import networkx as nx
import numpy as np
import psycopg2
from scipy.optimize import Bounds, LinearConstraint, milp


def resolver_recorrido_disney(
    fecha_visita,
    tiempo_max_minutos,
    id_entrada="0d9296c0-a76c-4578-b0f9-2ff4b4e385b5",
    atracciones_prioritarias=None,
    perfil_filtro=None,
):
    if atracciones_prioritarias is None:
        atracciones_prioritarias = []

    # ==========================================
    # 1. CONEXIÓN A POSTGRESQL Y EXTRACCIÓN
    # ==========================================
    try:
        with psycopg2.connect(
            dbname="parque_atracciones",
            user="usuario",
            password="usuario",
            host="localhost",
            port="5432",
        ) as conn:
            with conn.cursor() as cur:
                query_atracciones = """
                    SELECT a.id, a.nombre, a.entityType, COALESCE(te.tiempo_espera_minutos, 0)
                    FROM atracciones a
                    LEFT JOIN tiempos_espera te 
                        ON a.id = te.atraccion_id AND te.dia = %s
                """
                cur.execute(query_atracciones, (fecha_visita,))
                rows_atracciones = cur.fetchall()

                cur.execute(
                    "SELECT atraccion_1_id, atraccion_2_id, tiempo_recorrer FROM conexiones_parques"
                )
                rows_conexiones = cur.fetchall()
    except Exception as e:
        print(f"Error al conectar o consultar PostgreSQL: {e}")
        return

    # ==========================================
    # 2. CONSTRUCCIÓN DEL GRAFO PEATONAL
    # ==========================================
    G_caminos = nx.Graph()
    for u, v, tiempo in rows_conexiones:
        G_caminos.add_edge(u, v, weight=tiempo)

    # Respaldo automático si se pasó el otro ID de Main Street Station
    if id_entrada not in G_caminos:
        id_alternativo = "0d9296c0-a76c-4578-b0f9-2ff4b4e385b5"
        if id_alternativo in G_caminos:
            id_entrada = id_alternativo
        else:
            print(f"Error: El id_entrada '{id_entrada}' no tiene conexiones en la base de datos.")
            return

    # Matriz de caminos más cortos entre todo par de atracciones (Dijkstra)
    dist_caminata = dict(nx.all_pairs_dijkstra_path_length(G_caminos))

    tiempos_espera = {}
    nombres = {}
    juegos_candidatos = []
    DURACION_ESTANDAR_JUEGO = 3  # Minutos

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

    for p in atracciones_prioritarias:
        if p != id_entrada and p not in juegos_candidatos and p in dist_caminata.get(id_entrada, {}):
            juegos_candidatos.append(p)

    if not juegos_candidatos:
        print("No hay atracciones candidatas conectadas para evaluar.")
        return

    # ==========================================
    # 3. CONSTRUCCIÓN DE LA RED DEL OP
    # ==========================================
    DUMMY_SINK = "FIN_VIRTUAL"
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
    for p in atracciones_prioritarias:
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

    # ==========================================
    # 5. RECONSTRUCCIÓN DEL ITINERARIO ÓPTIMO
    # ==========================================
    if not resultado.success:
        print(f"No se encontró solución factible: {resultado.message}")
        return

    sol = resultado.x
    arcos_activos = {
        i: j for (i, j) in arcos_validos if sol[idx_x[i, j]] > 0.5
    }

    nodo_actual = id_entrada
    paso = 1
    tiempo_acumulado = 0

    print(
        f"\n=== ITINERARIO ÓPTIMO ({fecha_visita}) | Límite: {tiempo_max_minutos} min ==="
    )
    print(f"Punto de Partida: {nombres.get(id_entrada, id_entrada)}")

    while nodo_actual in arcos_activos:
        siguiente = arcos_activos[nodo_actual]
        if siguiente == DUMMY_SINK:
            break

        caminata = dist_caminata[nodo_actual][siguiente]
        espera = tiempos_espera.get(siguiente, 0)
        duracion = DURACION_ESTANDAR_JUEGO
        tiempo_tramo = caminata + espera + duracion
        tiempo_acumulado += tiempo_tramo

        print(f"\n{paso}. Ir a: {nombres.get(siguiente, siguiente)} ({siguiente})")
        print(f"   - Caminata: {caminata} min")
        print(f"   - Fila estimada: {espera} min")
        print(f"   - Duración juego: {duracion} min")
        print(f"   - Tiempo total acumulado: {tiempo_acumulado} min")

        nodo_actual = siguiente
        paso += 1

    total_juegos = int(round(sum(sol[idx_y[i]] for i in juegos_candidatos)))
    print("\n" + "=" * 55)
    print(f"Total atracciones disfrutadas: {total_juegos}")
    print(f"Tiempo total utilizado: {tiempo_acumulado} / {tiempo_max_minutos} min")


if __name__ == "__main__":
    resolver_recorrido_disney(
        fecha_visita="2026-11-01",
        tiempo_max_minutos=180,
        id_entrada="0d9296c0-a76c-4578-b0f9-2ff4b4e385b5",
        atracciones_prioritarias=[],
        perfil_filtro=None,
    )