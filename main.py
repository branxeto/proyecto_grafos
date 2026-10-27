import networkx as nx
import psycopg2
import pulp


def resolver_recorrido_disney(
    fecha_visita,
    tiempo_max_minutos,
    id_entrada="ENTRADA",
    atracciones_prioritarias=None,
    perfil_filtro=None,
):
  if atracciones_prioritarias is None:
    atracciones_prioritarias = []

  # ==========================================
  # 1. CONEXIÓN A POSTGRESQL Y EXTRACCIÓN
  # ==========================================
  conn = psycopg2.connect(
      dbname="parque_atracciones",
      user="usuario",
      password="usuario",  # <-- Modifica con tu contraseña
      host="localhost",
      port="5432",
  )
  cur = conn.cursor()

  # A. Obtener atracciones y tiempos de espera para la fecha indicada
  query_atracciones = """
        SELECT a.id, a.nombre, a.entityType, COALESCE(te.tiempo_espera_minutos, 0)
        FROM atracciones a
        LEFT JOIN tiempos_espera te 
            ON a.id = te.atraccion_id AND te.dia = %s
    """
  cur.execute(query_atracciones, (fecha_visita,))
  rows_atracciones = cur.fetchall()

  # B. Obtener todas las conexiones peatonales del parque
  cur.execute(
      "SELECT atraccion_1_id, atraccion_2_id, tiempo_recorrer FROM"
      " conexiones_parques"
  )
  rows_conexiones = cur.fetchall()

  cur.close()
  conn.close()

  # ==========================================
  # 2. CONSTRUCCIÓN DEL GRAFO PEATONAL
  # ==========================================
  G_caminos = nx.Graph()  # No dirigido, los caminos se recorren en ambos sentidos
  for u, v, tiempo in rows_conexiones:
    G_caminos.add_edge(u, v, weight=tiempo)

  # Matriz de caminos más cortos entre todo par de atracciones (en minutos)
  dist_caminata = dict(nx.all_pairs_dijkstra_path_length(G_caminos))

  # Filtrar atracciones según perfil (si aplica) excluyendo la entrada física
  tiempos_espera = {}
  nombres = {}
  juegos_candidatos = []

  DURACION_ESTANDAR_JUEGO = 3  # Minutos que dura el juego en sí

  for id_atr, nombre, tipo, espera in rows_atracciones:
    nombres[id_atr] = nombre
    tiempos_espera[id_atr] = espera
    if id_atr == id_entrada:
      continue

    # Si se especificó un perfil (ej: 'FAMILIAR', 'ADRENALINA')
    if perfil_filtro is None or tipo == perfil_filtro:
      juegos_candidatos.append(id_atr)

  # Validar que las atracciones prioritarias estén en la lista
  for p in atracciones_prioritarias:
    if p not in juegos_candidatos:
      juegos_candidatos.append(p)

  # ==========================================
  # 3. CONSTRUCCIÓN DE LA RED DEL OP
  # ==========================================
  # Nodos: [Entrada] + [Juegos candidatos] + [Sumidero Virtual]
  DUMMY_SINK = "FIN_VIRTUAL"
  nodos = [id_entrada] + juegos_candidatos + [DUMMY_SINK]

  # Matriz de tiempos de transición t[i][j]:
  # Tiempo de caminar desde 'i' hasta 'j' + Espera en fila de 'j' + Duración de 'j'
  t = {}
  for i in nodos:
    for j in nodos:
      if i == j:
        continue
      if j == DUMMY_SINK:
        # Llegar al fin virtual no cuesta tiempo (termina en el último juego)
        t[i, j] = 0
      elif i == DUMMY_SINK:
        t[i, j] = 999999
      else:
        # Distancia más corta por los senderos del parque
        caminata = dist_caminata.get(i, {}).get(j, 9999)
        espera = tiempos_espera.get(j, 0)
        duracion = DURACION_ESTANDAR_JUEGO
        t[i, j] = caminata + espera + duracion

  # ==========================================
  # 4. FORMULACIÓN Y RESOLUCIÓN EXACTA (PuLP)
  # ==========================================
  prob = pulp.LpProblem("Itinerario_Fantasilandia", pulp.LpMaximize)

  # Variables de decisión
  x = pulp.LpVariable.dicts(
      "x", ((i, j) for i in nodos for j in nodos if i != j), cat="Binary"
  )
  y = pulp.LpVariable.dicts("y", juegos_candidatos, cat="Binary")
  u = pulp.LpVariable.dicts(
      "u", nodos, lowBound=1, upBound=len(nodos), cat="Continuous"
  )

  # Constante pequeña para desempatar por menor tiempo consumido
  epsilon = 1.0 / (2.0 * tiempo_max_minutos)

  # Función Objetivo: Maximizar juegos visitados - tiempo total penalizado
  prob += pulp.lpSum(y[i] for i in juegos_candidatos) - epsilon * pulp.lpSum(
      t[i, j] * x[i, j] for i in nodos for j in nodos if i != j
  )

  # Restricción 1: Salir de la entrada física y llegar al fin virtual
  prob += pulp.lpSum(x[id_entrada, j] for j in juegos_candidatos) == 1
  prob += pulp.lpSum(x[i, DUMMY_SINK] for i in juegos_candidatos) == 1

  # Restricción 2: Conservación de flujo y visita única en cada juego
  for m in juegos_candidatos:
    prob += (
        pulp.lpSum(
            x[i, m] for i in nodos if i != m and i != DUMMY_SINK
        )  # Flujo entrante
        == y[m]
    )
    prob += (
        pulp.lpSum(
            x[m, j] for j in nodos if j != m and j != id_entrada
        )  # Flujo saliente
        == y[m]
    )

  # Restricción 3: Visitas obligatorias para atracciones prioritarias
  for p in atracciones_prioritarias:
    prob += y[p] == 1

  # Restricción 4: Presupuesto total de tiempo (T_max)
  prob += (
      pulp.lpSum(t[i, j] * x[i, j] for i in nodos for j in nodos if i != j)
      <= tiempo_max_minutos
  )

  # Restricción 5: Eliminación de subtours (MTZ)
  N_total = len(nodos)
  for i in nodos:
    if i != id_entrada and i != DUMMY_SINK:
      for j in nodos:
        if j != id_entrada and j != DUMMY_SINK and i != j:
          prob += u[i] - u[j] + 1 <= (N_total - 1) * (1 - x[i, j])

  # Resolver con solver CBC integrado
  prob.solve(pulp.PULP_CBC_CMD(msg=False))

  # ==========================================
  # 5. RECONSTRUCCIÓN DEL ITINERARIO ÓPTIMO
  # ==========================================
  if pulp.LpStatus[prob.status] != "Optimal":
    print("No se encontró una solución factible (revisar tiempo disponible).")
    return

  # Reconstruir la secuencia ordenada siguiendo los arcos activos
  arcos_activos = {
      i: j for (i, j) in x if pulp.value(x[i, j]) is not None and pulp.value(x[i, j]) > 0.5
  }

  nodo_actual = id_entrada
  paso = 1
  tiempo_acumulado = 0

  print(
      f"\n=== ITINERARIO ÓPTIMO ({fecha_visita}) | Límite: {tiempo_max_minutos} min ==="
  )
  print(f"Punto de Partida: {nombres.get(id_entrada, 'Entrada Principal')}")

  while nodo_actual != DUMMY_SINK:
    siguiente = arcos_activos[nodo_actual]
    if siguiente == DUMMY_SINK:
      break

    caminata = dist_caminata[nodo_actual][siguiente]
    espera = tiempos_espera[siguiente]
    duracion = DURACION_ESTANDAR_JUEGO
    tiempo_tramo = caminata + espera + duracion
    tiempo_acumulado += tiempo_tramo

    print(f"\n{paso}. Ir a: {nombres[siguiente]} ({siguiente})")
    print(f"   - Caminata: {caminata} min")
    print(f"   - Fila estimada: {espera} min")
    print(f"   - Duración juego: {duracion} min")
    print(f"   - Tiempo total acumulado: {tiempo_acumulado} min")

    nodo_actual = siguiente
    paso += 1

  print("\n" + "=" * 55)
  print(f"Total atracciones disfrutadas: {int(pulp.value(pulp.lpSum(y[i] for i in juegos_candidatos)))}")
  print(f"Tiempo total utilizado: {tiempo_acumulado} / {tiempo_max_minutos} min")