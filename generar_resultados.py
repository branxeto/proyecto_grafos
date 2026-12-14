import time
import networkx as nx
import numpy as np
import psycopg2
from scipy.optimize import Bounds, LinearConstraint, milp

DURACION_ESTANDAR_JUEGO = 3  # Minutos estándar arriba de cada atracción
FIN_VIRTUAL = "FIN_VIRTUAL"
ID_ENTRADA_DEFECTO = "0d9296c0-a76c-4578-b0f9-2ff4b4e385b5"
TIME_LIMIT_HIGHS = 60.0  # Segundos máximos por ejecución de HiGHS

DB_CONFIG = {
    "dbname": "parque_atracciones",
    "user": "usuario",
    "password": "usuario",
    "host": "localhost",
    "port": "5432",
}

# Palabras clave de las 10 atracciones de alta prioridad (P_i = 10) en Casos 2 y 3
CLAVES_ALTA_PRIORIDAD = [
    "phantom manor",
    "big thunder mountain",
    "indiana jones",
    "pirates of the caribbean",
    "buzz lightyear",
    "hyperspace mountain",
    "small world",
    "star tours",
    "autopia",
    "peter pan",
]

# Palabras clave de las 8 atracciones de prioridad media (P_i = 5) en Caso 3
CLAVES_MEDIA_PRIORIDAD = [
    "carrousel de lancelot",
    "orbitron",
    "casey jr",
    "mad hatter",
    "dumbo",
    "philharmagic",
    "blanche-neige",
    "pinocchio",
]


def normalizar_texto(texto):
    """Normaliza comillas, apóstrofes y mayúsculas para comparar nombres sin fallos."""
    return (
        texto.lower()
        .replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("–", "-")
        .replace("—", "-")
    )


def es_estacion_railroad(nombre):
    """Retorna True si la entidad corresponde a una estación de Disneyland Railroad."""
    return "disneyland railroad" in normalizar_texto(nombre)


def limpiar_latex(texto):
    """Formatea nombres de atracciones para pegar directo en tablas LaTeX."""
    t = texto.replace("’", "'").replace("‘", "'")
    if t.startswith('"') and t.endswith('"'):
        t = f"``{t[1:-1]}''"
    t = (
        t.replace("&", r"\&")
        .replace("_", r"\_")
        .replace("™", r"\texttrademark{}")
        .replace("®", r"\textregistered{}")
        .replace(" - ", " -- ")
    )
    return t


# ============================================================
# 1. EXTRACCIÓN DE DATOS DESDE POSTGRESQL
# ============================================================
def obtener_fechas_disponibles():
    """Devuelve las fechas (YYYY-MM-DD) registradas en tiempos_espera ordenadas."""
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT dia FROM tiempos_espera ORDER BY dia")
            return [str(fila[0]) for fila in cur.fetchall()]


def obtener_datos_parque(fecha_visita):
    """Etapa 1: Extrae atracciones, filas del día y senderos adyacentes desde PostgreSQL."""
    with psycopg2.connect(**DB_CONFIG) as conn:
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


# ============================================================
# 2. GRAFO PEATONAL (DIJKSTRA) Y RED DIRIGIDA DEL OP
# ============================================================
def calcular_distancias_peatonales(conexiones):
    """
    Etapa 2: Construye el grafo peatonal COMPLETO (incluyendo estaciones como nodos
    de paso) y calcula caminatas mínimas entre todo par mediante Dijkstra.
    """
    grafo_peatonal = nx.Graph()
    for origen, destino, minutos_caminata in conexiones:
        grafo_peatonal.add_edge(origen, destino, weight=minutos_caminata)

    distancias = dict(nx.all_pairs_dijkstra_path_length(grafo_peatonal))
    return grafo_peatonal, distancias


def filtrar_juegos_candidatos(rows_atracciones, id_entrada, dist_caminata, perfil_filtro=None):
    """
    Filtra las atracciones alcanzables desde la entrada, EXCLUYENDO la entrada
    y todas las estaciones de Disneyland Railroad.
    """
    nombres = {}
    tiempos_espera = {}
    juegos_candidatos = []
    estaciones_excluidas = []

    for id_atr, nombre, tipo, espera in rows_atracciones:
        nombres[id_atr] = nombre
        tiempos_espera[id_atr] = int(espera)

        if id_atr == id_entrada:
            continue

        if es_estacion_railroad(nombre):
            estaciones_excluidas.append((id_atr, nombre))
            continue

        if id_atr not in dist_caminata.get(id_entrada, {}):
            continue

        if perfil_filtro is None or tipo == perfil_filtro:
            juegos_candidatos.append(id_atr)

    return nombres, tiempos_espera, juegos_candidatos, estaciones_excluidas


def construir_red_op(id_entrada, juegos, dist_caminata, tiempos_espera):
    """
    Etapa 3: Construye el grafo dirigido del OP.
    Peso de cada arco (i, j) = caminata(i -> j) + espera(j) + duracion(j).
    """
    costos_arco = {(id_entrada, FIN_VIRTUAL): 0}

    for h in juegos:
        costos_arco[(id_entrada, h)] = (
            dist_caminata[id_entrada][h] + tiempos_espera[h] + DURACION_ESTANDAR_JUEGO
        )
        costos_arco[(h, FIN_VIRTUAL)] = 0

        for j in juegos:
            if h != j and j in dist_caminata.get(h, {}):
                costos_arco[(h, j)] = (
                    dist_caminata[h][j] + tiempos_espera[j] + DURACION_ESTANDAR_JUEGO
                )

    return costos_arco


# ============================================================
# 3. RESOLUCIÓN MILP DEL ORIENTEERING PROBLEM (SciPy / HiGHS)
# ============================================================
def resolver_milp_op(id_entrada, juegos, costos_arco, puntajes, tiempo_max, time_limit=TIME_LIMIT_HIGHS):
    """Etapa 4: Formula y resuelve el Orienteering Problem usando SciPy/HiGHS."""
    arcos = list(costos_arco.keys())
    num_arcos = len(arcos)
    num_juegos = len(juegos)
    total_vars = num_arcos + 2 * num_juegos

    idx_x = {arco: k for k, arco in enumerate(arcos)}
    idx_y = {juego: num_arcos + k for k, juego in enumerate(juegos)}
    idx_u = {juego: num_arcos + num_juegos + k for k, juego in enumerate(juegos)}

    # Función objetivo: min -sum(P_i * y_i) + epsilon * sum(t_ij * x_ij)
    epsilon = 1.0 / (2.0 * tiempo_max)
    c = np.zeros(total_vars)
    for arco, costo_tiempo in costos_arco.items():
        c[idx_x[arco]] = epsilon * costo_tiempo
    for juego in juegos:
        c[idx_y[juego]] = -float(puntajes[juego])

    # Dominios: x_ij e y_i binarias; u_i continuas en [1, |A|]
    lb = np.zeros(total_vars)
    ub = np.ones(total_vars)
    integrality = np.ones(total_vars)

    for juego in juegos:
        lb[idx_u[juego]] = 1.0
        ub[idx_u[juego]] = float(num_juegos)
        integrality[idx_u[juego]] = 0

    filas_A, lhs_b, rhs_b = [], [], []

    def agregar_restriccion(terminos, minimo, maximo):
        fila = np.zeros(total_vars)
        for indice, coef in terminos.items():
            fila[indice] = coef
        filas_A.append(fila)
        lhs_b.append(minimo)
        rhs_b.append(maximo)

    # Restricción 1a y 1b: Salida de entrada y llegada a FIN_VIRTUAL
    salidas_entrada = {
        idx_x[(id_entrada, j)]: 1.0
        for j in juegos + [FIN_VIRTUAL]
        if (id_entrada, j) in idx_x
    }
    agregar_restriccion(salidas_entrada, 1.0, 1.0)

    llegadas_fin = {
        idx_x[(i, FIN_VIRTUAL)]: 1.0
        for i in [id_entrada] + juegos
        if (i, FIN_VIRTUAL) in idx_x
    }
    agregar_restriccion(llegadas_fin, 1.0, 1.0)

    # Restricción 2: Conservación de flujo y unicidad
    for m in juegos:
        entrantes = {idx_x[(i, m)]: 1.0 for i in [id_entrada] + juegos if (i, m) in idx_x}
        entrantes[idx_y[m]] = -1.0
        agregar_restriccion(entrantes, 0.0, 0.0)

        salientes = {idx_x[(m, j)]: 1.0 for j in juegos + [FIN_VIRTUAL] if (m, j) in idx_x}
        salientes[idx_y[m]] = -1.0
        agregar_restriccion(salientes, 0.0, 0.0)

    # Restricción 3: Presupuesto máximo de tiempo (T_max)
    terminos_tiempo = {idx_x[arco]: costo for arco, costo in costos_arco.items()}
    agregar_restriccion(terminos_tiempo, -np.inf, float(tiempo_max))

    # Restricción 4: Eliminación de subtours MTZ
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

    t0 = time.perf_counter()
    resultado = milp(
        c=c,
        integrality=integrality,
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(np.array(filas_A), lhs_b, rhs_b),
        options={"time_limit": time_limit},
    )
    segundos = time.perf_counter() - t0
    return resultado, idx_x, idx_y, segundos


def reconstruir_ruta(resultado, idx_x, id_entrada, nombres, dist_caminata, tiempos_espera, puntajes):
    """Etapa 5: Reconstruye la secuencia ordenada de atracciones desde la solución del MILP."""
    sol = resultado.x
    arcos_activos = {i: j for (i, j), k in idx_x.items() if sol[k] > 0.5}

    pasos = []
    nodo_actual = id_entrada
    tiempo_acum = 0
    tot_cam = tot_esp = tot_dur = tot_pts = 0

    while nodo_actual in arcos_activos:
        siguiente = arcos_activos[nodo_actual]
        if siguiente == FIN_VIRTUAL:
            break

        cam = int(dist_caminata[nodo_actual][siguiente])
        esp = int(tiempos_espera[siguiente])
        dur = int(DURACION_ESTANDAR_JUEGO)
        pts = int(puntajes[siguiente])
        tiempo_acum += cam + esp + dur

        tot_cam += cam
        tot_esp += esp
        tot_dur += dur
        tot_pts += pts

        pasos.append(
            {
                "id": siguiente,
                "nombre": nombres[siguiente],
                "puntaje": pts,
                "caminata": cam,
                "espera": esp,
                "duracion": dur,
                "acumulado": tiempo_acum,
            }
        )
        nodo_actual = siguiente

    resumen = {
        "juegos": len(pasos),
        "puntaje": tot_pts,
        "caminata": tot_cam,
        "espera": tot_esp,
        "duracion": tot_dur,
        "tiempo_usado": tiempo_acum,
    }
    return pasos, resumen


# ============================================================
# 4. LÍNEA BASE (VECINO MÁS CERCANO) Y CONSULTA INDIVIDUAL
# ============================================================
def simular_vecino_mas_cercano(id_entrada, juegos, dist_caminata, tiempos_espera, puntajes, tiempo_max):
    """Estrategia intuitiva sin optimización: camina siempre al juego no visitado más cercano."""
    actual = id_entrada
    visitados = set()
    tot_cam = tot_esp = tot_dur = tot_pts = tiempo_acum = 0

    while True:
        candidatos = [
            j
            for j in juegos
            if j not in visitados
            and j in dist_caminata.get(actual, {})
            and tiempo_acum + dist_caminata[actual][j] + tiempos_espera[j] + DURACION_ESTANDAR_JUEGO <= tiempo_max
        ]
        if not candidatos:
            break

        siguiente = min(candidatos, key=lambda j: dist_caminata[actual][j])
        cam = int(dist_caminata[actual][siguiente])
        esp = int(tiempos_espera[siguiente])
        dur = int(DURACION_ESTANDAR_JUEGO)

        tot_cam += cam
        tot_esp += esp
        tot_dur += dur
        tiempo_acum += cam + esp + dur
        tot_pts += int(puntajes[siguiente])
        visitados.add(siguiente)
        actual = siguiente

    return {
        "juegos": len(visitados),
        "puntaje": tot_pts,
        "caminata": tot_cam,
        "espera": tot_esp,
        "duracion": tot_dur,
        "tiempo_usado": tiempo_acum,
    }


def resolver_recorrido_disney(
    fecha_visita,
    tiempo_max_minutos,
    id_entrada=ID_ENTRADA_DEFECTO,
    puntajes_interes=None,
    perfil_filtro=None,
):
    """Función individual para consultar un itinerario óptimo sin estaciones de tren."""
    puntajes_interes = puntajes_interes or {}

    if tiempo_max_minutos <= 0:
        print("El tiempo disponible debe ser mayor a 0 minutos.")
        return

    rows_atracciones, rows_conexiones = obtener_datos_parque(fecha_visita)
    grafo_peatonal, dist_caminata = calcular_distancias_peatonales(rows_conexiones)

    if id_entrada not in grafo_peatonal:
        print(f"Error: El id_entrada '{id_entrada}' no tiene conexiones en la base de datos.")
        return

    nombres, tiempos_espera, juegos_base, _ = filtrar_juegos_candidatos(
        rows_atracciones, id_entrada, dist_caminata, perfil_filtro
    )

    juegos_candidatos = []
    puntajes = {}
    for id_atr in juegos_base:
        p = int(puntajes_interes.get(id_atr, 1))
        if p > 0:
            juegos_candidatos.append(id_atr)
            puntajes[id_atr] = p

    costos_arco = construir_red_op(id_entrada, juegos_candidatos, dist_caminata, tiempos_espera)
    resultado, idx_x, _, segundos = resolver_milp_op(
        id_entrada, juegos_candidatos, costos_arco, puntajes, tiempo_max_minutos
    )

    if resultado.x is None:
        print(f"No se encontró solución factible: {resultado.message}")
        return

    pasos, res = reconstruir_ruta(
        resultado, idx_x, id_entrada, nombres, dist_caminata, tiempos_espera, puntajes
    )

    print(f"\n=== ITINERARIO ÓPTIMO ({fecha_visita}) | Límite: {tiempo_max_minutos} min ({segundos:.2f} s) ===")
    print(f"Punto de Partida: {nombres.get(id_entrada, id_entrada)}")
    for idx, p in enumerate(pasos, start=1):
        print(f"\n{idx}. Ir a: {p['nombre']} (Interés: {p['puntaje']})")
        print(f"   - Caminata: {p['caminata']} min | Fila: {p['espera']} min | Juego: {p['duracion']} min")
        print(f"   - Tiempo acumulado: {p['acumulado']} min")

    print("\n" + "=" * 55)
    print(f"Total atracciones disfrutadas: {res['juegos']}")
    print(f"Puntaje total de interés obtenido: {res['puntaje']}")
    print(f"Tiempo total utilizado: {res['tiempo_usado']} / {tiempo_max_minutos} min")


# ============================================================
# 5. GENERADOR DE TABLAS LATEX PARA EL INFORME (SIN ESTACIONES)
# ============================================================
def buscar_ids_por_claves(juegos, nombres, claves):
    """Encuentra los IDs de atracciones candidatas cuyos nombres coinciden con las claves."""
    ids_encontrados = set()
    for clave in claves:
        coincidencias = [
            j for j in juegos if clave in normalizar_texto(nombres[j])
        ]
        if not coincidencias:
            print(f"[AVISO] No se encontró atracción para la clave: '{clave}'")
        else:
            ids_encontrados.update(coincidencias)
    return ids_encontrados


def imprimir_tabla_itinerario_latex(titulo, pasos, res, tiempo_max):
    print("\n" + "=" * 80)
    print(titulo)
    print("=" * 80)
    print("0  & Entrada (Main Street Station) & --- & --- & --- & --- & 0 \\\\")
    for idx, p in enumerate(pasos, start=1):
        print(
            f"{idx:<2} & {limpiar_latex(p['nombre'])} & {p['puntaje']} & "
            f"{p['caminata']} & {p['espera']} & {p['duracion']} & {p['acumulado']} \\\\"
        )
    print(r"\hline")
    print(
        f"\\multicolumn{{2}}{{l}}{{\\textbf{{Total recorrido}}}} & "
        f"\\textbf{{{res['puntaje']}}} & \\textbf{{{res['caminata']}}} & "
        f"\\textbf{{{res['espera']}}} & \\textbf{{{res['duracion']}}} & "
        f"\\textbf{{{res['tiempo_usado']} / {tiempo_max}}} \\\\"
    )

    t = res["tiempo_usado"] or 1
    n = res["juegos"] or 1
    print(
        f"\n[Métricas] Juegos: {res['juegos']} | Puntaje: {res['puntaje']} | "
        f"Caminata: {res['caminata']} min ({res['caminata']/t*100:.1f}%, prom {res['caminata']/n:.1f}/tramo) | "
        f"Espera: {res['espera']} min ({res['espera']/t*100:.1f}%, prom {res['espera']/n:.1f}/juego) | "
        f"Duración: {res['duracion']} min ({res['duracion']/t*100:.1f}%)"
    )


def generar_tablas_informe(fecha_casos=None, tiempo_max=240, id_entrada=ID_ENTRADA_DEFECTO):
    """Genera todas las tablas de la Sección 6 excluyendo las estaciones Disneyland Railroad."""
    fechas_bd = obtener_fechas_disponibles()
    if not fechas_bd:
        print("No se encontraron fechas en la tabla tiempos_espera.")
        return

    if fecha_casos is None:
        fecha_casos = fechas_bd[0]

    rows_atr_base, rows_conexiones = obtener_datos_parque(fecha_casos)
    grafo_peatonal, dist_caminata = calcular_distancias_peatonales(rows_conexiones)

    if id_entrada not in grafo_peatonal:
        print(f"Error: El id_entrada '{id_entrada}' no tiene conexiones en la base de datos.")
        return

    nombres, _, juegos_base, estaciones_excluidas = filtrar_juegos_candidatos(
        rows_atr_base, id_entrada, dist_caminata
    )

    print("=" * 80)
    print("VERIFICACIÓN DE FILTRO DE ESTACIONES DISNEYLAND RAILROAD")
    print("=" * 80)
    print(f"Entrada (fija): {nombres.get(id_entrada, id_entrada)} ({id_entrada})")
    print(f"Estaciones excluidas de candidatas ({len(estaciones_excluidas)}):")
    for id_est, nom_est in estaciones_excluidas:
        print(f"  - {nom_est} ({id_est})")
    print(f"Total atracciones candidatas válidas (|A|): {len(juegos_base)}")

    # Promedio de caminata entre todos los pares de nodos válidos (entrada + juegos candidatos)
    nodos_validos = [id_entrada] + juegos_base
    caminatas_validas = [
        dist_caminata[u][v]
        for u in nodos_validos
        for v in nodos_validos
        if u != v and v in dist_caminata.get(u, {})
    ]
    prom_caminata = float(np.mean(caminatas_validas))

    # ------------------------------------------------------------
    # TABLA 1: tab:datos_reales (todas las fechas en PostgreSQL)
    # ------------------------------------------------------------
    print("\n" + "=" * 80)
    print("1. FILAS LATEX PARA tab:datos_reales (SIN ESTACIONES DISNEYLAND RAILROAD)")
    print("=" * 80)
    for fecha in fechas_bd:
        rows_f, _ = obtener_datos_parque(fecha)
        _, esperas_f, juegos_f, _ = filtrar_juegos_candidatos(rows_f, id_entrada, dist_caminata)
        lista_esp = [esperas_f[j] for j in juegos_f]
        print(
            f"{fecha} & {np.mean(lista_esp):.1f} & {max(lista_esp)} & {prom_caminata:.1f} \\\\  "
            f"% (|A|={len(juegos_f)} juegos)"
        )

    # ------------------------------------------------------------
    # PREPARAR LOS 3 CASOS EN fecha_casos
    # ------------------------------------------------------------
    rows_atr, _ = obtener_datos_parque(fecha_casos)
    nombres, tiempos_espera, juegos, _ = filtrar_juegos_candidatos(
        rows_atr, id_entrada, dist_caminata
    )
    costos_arco = construir_red_op(id_entrada, juegos, dist_caminata, tiempos_espera)

    ids_alta = buscar_ids_por_claves(juegos, nombres, CLAVES_ALTA_PRIORIDAD)
    ids_media = buscar_ids_por_claves(juegos, nombres, CLAVES_MEDIA_PRIORIDAD) - ids_alta

    print(f"\nFecha evaluada para Casos 1, 2 y 3: {fecha_casos} | T_max = {tiempo_max} min")
    print(f"Atracciones con P_i=10 encontradas ({len(ids_alta)}): {[nombres[i] for i in ids_alta]}")
    print(f"Atracciones con P_i=5  encontradas ({len(ids_media)}): {[nombres[i] for i in ids_media]}")

    puntajes_c1 = {j: 5 for j in juegos}
    puntajes_c2 = {j: (10 if j in ids_alta else 1) for j in juegos}
    puntajes_c3 = {
        j: (10 if j in ids_alta else (5 if j in ids_media else 1)) for j in juegos
    }

    casos = [
        ("Caso 1: Uniforme ($P_i = 5$)", "2. FILAS LATEX PARA tab:itinerario_c1", puntajes_c1),
        ("Caso 2: 10 con $P_i=10$, resto $1$", "3. FILAS LATEX PARA tab:itinerario_c2", puntajes_c2),
        ("Caso 3: 10 ($10$), 8 ($5$), resto ($1$)", "4. FILAS LATEX PARA tab:itinerario_c3", puntajes_c3),
    ]

    resumen_global = {}

    for etiqueta, titulo_tabla, puntajes in casos:
        resultado, idx_x, _, segs = resolver_milp_op(
            id_entrada, juegos, costos_arco, puntajes, tiempo_max
        )
        if resultado.x is None:
            print(f"\n[ERROR] {etiqueta} sin solución factible: {resultado.message}")
            continue

        estado_txt = "Óptimo exacto" if resultado.success else "Límite de tiempo*"
        pasos, res = reconstruir_ruta(
            resultado, idx_x, id_entrada, nombres, dist_caminata, tiempos_espera, puntajes
        )
        imprimir_tabla_itinerario_latex(f"{titulo_tabla} ({fecha_casos})", pasos, res, tiempo_max)

        visitados_ids = {p["id"] for p in pasos}
        if etiqueta.startswith("Caso 2") or etiqueta.startswith("Caso 3"):
            desc_alta = [(nombres[i], tiempos_espera[i]) for i in ids_alta if i not in visitados_ids]
            print(f"  -> Prioritarias (P_i=10) incluidas: {len(ids_alta) - len(desc_alta)}/{len(ids_alta)} | Descartadas: {desc_alta}")
        if etiqueta.startswith("Caso 3"):
            desc_media = [(nombres[i], tiempos_espera[i]) for i in ids_media if i not in visitados_ids]
            print(f"  -> Intermedias (P_i=5) incluidas: {len(ids_media) - len(desc_media)}/{len(ids_media)} | Descartadas: {desc_media}")

        resumen_global[etiqueta] = (res, segs, estado_txt)

    # Línea Base (Vecino más cercano bajo las condiciones del Caso 1)
    res_lb = simular_vecino_mas_cercano(
        id_entrada, juegos, dist_caminata, tiempos_espera, puntajes_c1, tiempo_max
    )

    # ------------------------------------------------------------
    # TABLA 5: tab:resumen_casos
    # ------------------------------------------------------------
    print("\n" + "=" * 80)
    print("5. FILAS LATEX PARA tab:resumen_casos")
    print("=" * 80)
    for etiqueta, (res, segs, estado_txt) in resumen_global.items():
        print(
            f"{etiqueta} & {res['juegos']} & {res['puntaje']} & {res['caminata']} & "
            f"{res['espera']} & {res['tiempo_usado']} / {tiempo_max} & {segs:.2f} & {estado_txt} \\\\"
        )
        if etiqueta.startswith("Caso 1"):
            print(
                f"Línea Base (Cercanía, Caso 1) & {res_lb['juegos']} & {res_lb['puntaje']} & "
                f"{res_lb['caminata']} & {res_lb['espera']} & {res_lb['tiempo_usado']} / {tiempo_max} & "
                f"--- & Heurística simple \\\\"
            )

    # ------------------------------------------------------------
    # MÉTRICAS COMPARATIVAS PARA EL TEXTO DE LA SECCIÓN 6.4
    # ------------------------------------------------------------
    print("\n" + "=" * 80)
    print("6. MÉTRICAS COMPARATIVAS PARA ACTUALIZAR EL TEXTO (SECCIÓN 6.4)")
    print("=" * 80)
    c1 = resumen_global["Caso 1: Uniforme ($P_i = 5$)"][0]
    c2 = resumen_global["Caso 2: 10 con $P_i=10$, resto $1$"][0]
    c3 = resumen_global["Caso 3: 10 ($10$), 8 ($5$), resto ($1$)"][0]

    mejora_lb = ((c1["juegos"] - res_lb["juegos"]) / res_lb["juegos"] * 100.0) if res_lb["juegos"] else 0.0
    mejora_c2_c3 = ((c3["puntaje"] - c2["puntaje"]) / c2["puntaje"] * 100.0) if c2["puntaje"] else 0.0
    red_cam = ((c1["caminata"] - c3["caminata"]) / c1["caminata"] * 100.0) if c1["caminata"] else 0.0

    print(f"- Cantidad de atracciones candidatas sin estaciones (|A|): {len(juegos)}")
    print(f"- Mejora Caso 1 vs Línea Base: {c1['juegos']} vs {res_lb['juegos']} juegos (+{mejora_lb:.1f}%)")
    print(f"- Aumento de puntaje Caso 2 -> Caso 3: {c2['puntaje']} -> {c3['puntaje']} pts (+{mejora_c2_c3:.1f}%)")
    print(f"- Reducción de caminata Caso 1 -> Caso 3: {c1['caminata']} -> {c3['caminata']} min (-{red_cam:.1f}%)")


if __name__ == "__main__":
    # Cambia fecha_casos a la fecha exacta que quieras evaluar (ej. "2026-11-07")
    # o déjalo en None para tomar automáticamente la primera fecha disponible en PostgreSQL.
    generar_tablas_informe(
        fecha_casos=None,
        tiempo_max=240,
        id_entrada=ID_ENTRADA_DEFECTO,
    )