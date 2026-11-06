"""Reporte de calidad de datos para el grafo peatonal de Disneyland Park Paris.

Conecta a la BD local (localhost:5432, usuario/usuario, parque_atracciones),
cruza con el GeoJSON de OSM y escribe reports/calidad_datos.md.
"""
import json
import math
import unicodedata
from datetime import date

import networkx as nx
import psycopg2

GEOJSON_PATH = "data/osm/disneyland_park.geojson"
REPORT_PATH = "reports/calidad_datos.md"
ID_ENTRADA = "0d9296c0-a76c-4578-b0f9-2ff4b4e385b5"
NOMBRE_ENTRADA_ESPERADO = "Disneyland Railroad Main Street Station"
NODOS_ESPERADOS = 37
ARISTAS_ESPERADAS = 39
ARISTAS_ORIGINALES = 36
FILAS_CONEXIONES_ESPERADAS = 150
DIA_EN_CURSO = date(2026, 11, 6)
UMBRAL_DISTANCIA_M = 40.0
SIN_MATCH_ESPERADOS = {"Frontierland Playground", "Pirates' Beach"}

# db/03-correccion-conexiones.sql: aristas erróneas eliminadas y corregidas agregadas
# (ver comentario en ese archivo). scrapper.cpp conserva la versión original sin modificar.
ARISTAS_ELIMINADAS_03 = [
    ("Dumbo the Flying Elephant", "Mickey’s PhilharMagic"),
    ("Peter Pan's Flight", "Mickey’s PhilharMagic"),
]
ARISTAS_AGREGADAS_03 = [
    ("Dumbo the Flying Elephant", "Peter Pan's Flight"),
    ("Mickey’s PhilharMagic", "Star Tours: The Adventures Continue*"),
    ("Mickey’s PhilharMagic", "Les Mystères du Nautilus"),
]

CONN_PARAMS = dict(host="localhost", port=5432, dbname="parque_atracciones", user="usuario", password="usuario")


def conectar():
    return psycopg2.connect(**CONN_PARAMS)


def normalizar_nombre(nombre: str) -> str:
    if nombre is None:
        return ""
    s = nombre.replace("présenté par", "presented by")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    for ch in ["®", "™", "’", "'", '"', "“", "”", "‘"]:
        s = s.replace(ch, "")
    s = " ".join(s.split())
    return s


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def cargar_osm():
    with open(GEOJSON_PATH, encoding="utf-8") as f:
        gj = json.load(f)
    por_nombre = {}
    for feat in gj["features"]:
        props = feat["properties"]
        geom = feat.get("geometry") or {}
        if geom.get("type") != "Point":
            continue
        lon, lat = geom["coordinates"][0], geom["coordinates"][1]
        es_atraccion = props.get("tourism") == "attraction"
        for campo in ("name", "name:en", "official_name:en"):
            valor = props.get(campo)
            if not valor:
                continue
            clave = normalizar_nombre(valor)
            if not clave:
                continue
            existente = por_nombre.get(clave)
            if existente is None or (es_atraccion and not existente["tourism_attraction"]):
                por_nombre[clave] = {"lat": lat, "lon": lon, "nombre_osm": valor, "tourism_attraction": es_atraccion}
    return por_nombre


def seccion_conteos(cur):
    cur.execute(
        "SELECT (SELECT count(*) FROM atracciones), (SELECT count(*) FROM conexiones_parques), "
        "(SELECT count(*) FROM tiempos_espera)"
    )
    n_atr, n_con, n_esp = cur.fetchone()
    lineas = [
        "## 1. Conteos generales\n",
        f"- `tiempos_espera`: **{n_esp}** filas.\n",
        f"- Atracciones (todas las `entityType = ATTRACTION` de la API): **{n_atr}**.\n",
        f"- Filas en `conexiones_parques`: **{n_con}** (esperado {FILAS_CONEXIONES_ESPERADAS}).\n",
        (
            f"\nExplicación de las {FILAS_CONEXIONES_ESPERADAS} filas: {ARISTAS_ESPERADAS} aristas no dirigidas en "
            f"total = {ARISTAS_ORIGINALES} originales de `conexiones_manuales` en `scrapper.cpp` (cada una con 4 "
            "filas: el par se declara en ambos sentidos × cada declaración inserta ida y vuelta → "
            f"{ARISTAS_ORIGINALES} × 4 = {ARISTAS_ORIGINALES * 4} filas) + "
            f"{len(ARISTAS_AGREGADAS_03)} agregadas por `db/03-correccion-conexiones.sql` (cada una con 2 filas: "
            f"ida y vuelta → {len(ARISTAS_AGREGADAS_03)} × 2 = {len(ARISTAS_AGREGADAS_03) * 2} filas) = "
            f"{ARISTAS_ORIGINALES * 4 + len(ARISTAS_AGREGADAS_03) * 2} filas. Ver sección 8.\n"
        ),
    ]
    return lineas, n_atr, n_con, n_esp


def seccion_nodos_entrada(cur):
    cur.execute(
        "SELECT DISTINCT atraccion_1_id FROM conexiones_parques "
        "UNION SELECT DISTINCT atraccion_2_id FROM conexiones_parques"
    )
    nodos = {r[0] for r in cur.fetchall()}
    cur.execute("SELECT id, nombre FROM atracciones WHERE id = %s", (ID_ENTRADA,))
    fila = cur.fetchone()
    lineas = ["\n## 2. Nodos del grafo y nodo de entrada\n"]
    lineas.append(f"- Nodos distintos en `conexiones_parques`: **{len(nodos)}** (esperado {NODOS_ESPERADOS}).\n")
    if fila is None:
        lineas.append(f"- ⚠️ El id de entrada `{ID_ENTRADA}` **no existe** en `atracciones`.\n")
    else:
        _, nombre = fila
        ok = nombre == NOMBRE_ENTRADA_ESPERADO
        marca = "✅" if ok else "⚠️"
        lineas.append(f"- Id de entrada `{ID_ENTRADA}` → nombre en BD: \"{nombre}\" {marca}\n")
        if ID_ENTRADA in nodos:
            lineas.append("- El id de entrada **tiene conexiones** en el grafo. ✅\n")
        else:
            lineas.append("- ⚠️ El id de entrada **no tiene conexiones** en `conexiones_parques`.\n")
    return lineas, nodos


def seccion_atracciones_fuera_del_grafo(cur, nodos):
    cur.execute("SELECT id, nombre, latitud, longitud FROM atracciones ORDER BY nombre")
    todas = cur.fetchall()
    fuera = [r for r in todas if r[0] not in nodos]
    lineas = ["\n## 3. Atracciones fuera del grafo\n"]
    lineas.append(
        "Atracciones devueltas por la API (`entityType = ATTRACTION`) que no aparecen en ninguna fila de "
        f"`conexiones_parques` (esperado: exactamente 1).\n\n"
    )
    if not fuera:
        lineas.append("Ninguna. ⚠️ (se esperaba 1)\n")
    else:
        lineas.append("| id | nombre | latitud | longitud |\n|---|---|---|---|\n")
        for id_, nombre, lat, lon in fuera:
            lineas.append(f"| {id_} | {nombre} | {lat} | {lon} |\n")
        marca = "✅" if len(fuera) == 1 else "⚠️"
        lineas.append(f"\nTotal fuera del grafo: **{len(fuera)}** {marca}\n")
    return lineas


def seccion_nulos(cur):
    cur.execute(
        "SELECT id, nombre, latitud, longitud FROM atracciones "
        "WHERE latitud IS NULL OR longitud IS NULL OR latitud = 0.0 OR longitud = 0.0 "
        "ORDER BY nombre"
    )
    filas = cur.fetchall()
    lineas = ["\n## 4. Nodos con coordenadas NULL o sospechosas\n"]
    if not filas:
        lineas.append("Ninguno. ✅\n")
        return lineas
    lineas.append("| id | nombre | latitud | longitud | observación |\n|---|---|---|---|---|\n")
    for id_, nombre, lat, lon in filas:
        if lat is None or lon is None:
            obs = "NULL"
        else:
            obs = "⚠️ sospechoso (0.0)"
        lineas.append(f"| {id_} | {nombre} | {lat} | {lon} | {obs} |\n")
    return lineas


def seccion_cruce_osm(cur):
    cur.execute("SELECT id, nombre, latitud, longitud FROM atracciones ORDER BY nombre")
    atracciones = cur.fetchall()
    osm = cargar_osm()

    lineas = ["\n## 5. Cruce con GeoJSON de OSM\n"]
    lineas.append(
        "| nombre | coord API (lat, lon) | coord OSM (lat, lon) | distancia (m) | alerta |\n"
        "|---|---|---|---|---|\n"
    )
    sin_match = []
    for id_, nombre, lat, lon in atracciones:
        clave = normalizar_nombre(nombre)
        match = osm.get(clave)
        if match is None:
            lineas.append(f"| {nombre} | ({lat}, {lon}) | — | — | ⚠️ sin match |\n")
            sin_match.append(nombre)
            continue
        if lat is None or lon is None:
            lineas.append(f"| {nombre} | ({lat}, {lon}) | ({match['lat']}, {match['lon']}) | — | ⚠️ sin coord API |\n")
            continue
        dist = haversine_m(lat, lon, match["lat"], match["lon"])
        alerta = "⚠️ > 40 m" if dist > UMBRAL_DISTANCIA_M else "✅"
        lineas.append(f"| {nombre} | ({lat:.6f}, {lon:.6f}) | ({match['lat']:.6f}, {match['lon']:.6f}) | {dist:.1f} | {alerta} |\n")

    lineas.append(f"\nSin match en OSM: {', '.join(sin_match) if sin_match else 'ninguna'}.\n")
    esperados_ok = set(sin_match) == SIN_MATCH_ESPERADOS
    marca = "✅" if esperados_ok else "⚠️"
    lineas.append(f"Esperado sin match: {', '.join(sorted(SIN_MATCH_ESPERADOS))} {marca}\n")
    return lineas


def seccion_fechas(cur, nodos):
    cur.execute("SELECT DISTINCT dia FROM tiempos_espera ORDER BY dia")
    fechas = [r[0] for r in cur.fetchall()]

    conteos_por_fecha = {}
    for fecha in fechas:
        cur.execute(
            "SELECT atraccion_id, tiempo_espera_minutos FROM tiempos_espera WHERE dia = %s", (fecha,)
        )
        filas = cur.fetchall()
        ids_con_dato = {r[0] for r in filas if r[0] in nodos}
        con_cero = sum(1 for r in filas if r[0] in nodos and r[1] == 0)
        conteos_por_fecha[fecha] = (len(ids_con_dato), con_cero)

    max_nodos_con_dato = max((v[0] for v in conteos_por_fecha.values()), default=0)

    lineas = ["\n## 6. Fechas disponibles en `tiempos_espera`\n"]
    lineas.append(
        "`completa` = true si nodos con dato en esa fecha == máximo de nodos con dato entre todas las fechas "
        f"(máximo observado: {max_nodos_con_dato}).\n\n"
    )
    lineas.append(
        "| fecha | nodos con dato (de 37) | nodos con espera = 0 | completa | observación |\n"
        "|---|---|---|---|---|\n"
    )
    for fecha in fechas:
        n_con_dato, con_cero = conteos_por_fecha[fecha]
        completa = n_con_dato == max_nodos_con_dato
        obs = "día en curso" if fecha == DIA_EN_CURSO else ""
        lineas.append(
            f"| {fecha} | {n_con_dato} | {con_cero} | {'true' if completa else 'false'} | {obs} |\n"
        )
    return lineas, fechas


def seccion_fechas_detalle(cur, nodos, fechas):
    cur.execute("SELECT id, nombre FROM atracciones")
    nombres = dict(cur.fetchall())

    cur.execute("SELECT DISTINCT atraccion_id FROM tiempos_espera")
    ids_con_alguna_espera = {r[0] for r in cur.fetchall()}
    sin_ninguna = sorted(nodos - ids_con_alguna_espera)

    fecha_ref = date(2026, 11, 1)
    cur.execute(
        "SELECT atraccion_id FROM tiempos_espera WHERE dia = %s AND tiempo_espera_minutos = 0", (fecha_ref,)
    )
    ids_cero = sorted({r[0] for r in cur.fetchall() if r[0] in nodos})

    cur.execute(
        "SELECT DISTINCT atraccion_id FROM tiempos_espera WHERE dia != %s AND tiempo_espera_minutos > 0",
        (fecha_ref,),
    )
    alguna_vez_mayor_cero = {r[0] for r in cur.fetchall()}

    lineas = ["\n## 6b. Detalle de esperas\n"]

    lineas.append(
        "\n### Nodos sin dato por fecha (reconciliación con §6)\n"
        "La §6 cuenta, por fecha, cuántos de los 37 nodos tienen al menos una fila en "
        "`tiempos_espera` para esa fecha. Ese conteo varía por fecha y **no** es lo mismo que "
        "\"nunca tiene dato en ninguna fecha\" (eso se lista en la siguiente subsección, con 3 "
        "nodos). La diferencia (p. ej. 4 nodos sin dato el 2026-11-01 vs. 3 nodos sin dato "
        "nunca) se explica porque un nodo puede tener dato en unas fechas y no en otras.\n\n"
    )
    lineas.append("| fecha | nodos sin dato (nombre) |\n|---|---|\n")
    for fecha in fechas:
        cur.execute(
            "SELECT a.nombre FROM atracciones a WHERE a.id IN %s "
            "AND NOT EXISTS (SELECT 1 FROM tiempos_espera t WHERE t.atraccion_id = a.id AND t.dia = %s) "
            "ORDER BY a.nombre",
            (tuple(nodos), fecha),
        )
        faltantes = [r[0] for r in cur.fetchall()]
        lineas.append(f"| {fecha} | {', '.join(faltantes) if faltantes else '—'} |\n")

    lineas.append(f"\n### Nodos del grafo sin ninguna fila en `tiempos_espera` (ninguna fecha)\n")
    if not sin_ninguna:
        lineas.append("Ninguno.\n")
    else:
        lineas.append("| id | nombre |\n|---|---|\n")
        for id_ in sin_ninguna:
            lineas.append(f"| {id_} | {nombres.get(id_, id_)} |\n")

    lineas.append(f"\n### Nodos con `tiempo_espera_minutos = 0` en {fecha_ref}\n")
    if not ids_cero:
        lineas.append("Ninguno.\n")
    else:
        lineas.append("| id | nombre | alguna_vez_>0 |\n|---|---|---|\n")
        for id_ in ids_cero:
            alguna_vez = id_ in alguna_vez_mayor_cero
            lineas.append(f"| {id_} | {nombres.get(id_, id_)} | {'true' if alguna_vez else 'false'} |\n")

    return lineas


def seccion_grafo(cur):
    cur.execute("SELECT atraccion_1_id, atraccion_2_id, tiempo_recorrer FROM conexiones_parques")
    filas = cur.fetchall()

    G = nx.Graph()
    tiempos_por_par = {}
    for a, b, t in filas:
        G.add_edge(a, b)
        clave = tuple(sorted((a, b)))
        tiempos_por_par.setdefault(clave, []).append(t)

    n_componentes = nx.number_connected_components(G)
    n_aristas = G.number_of_edges()

    cur.execute("SELECT id, nombre FROM atracciones")
    nombres = dict(cur.fetchall())
    nombre_a_id = {v: k for k, v in nombres.items()}

    claves_agregadas_03 = set()
    for a, b in ARISTAS_AGREGADAS_03:
        if a in nombre_a_id and b in nombre_a_id:
            claves_agregadas_03.add(tuple(sorted((nombre_a_id[a], nombre_a_id[b]))))

    lineas = ["\n## 7. Estructura del grafo\n"]
    lineas.append(f"- Componentes conexos: **{n_componentes}** (esperado 1).\n")
    lineas.append(f"- Aristas no dirigidas únicas: **{n_aristas}** (esperado {ARISTAS_ESPERADAS}).\n")

    inconsistentes = []
    for clave, lista_tiempos in tiempos_por_par.items():
        esperado = 2 if clave in claves_agregadas_03 else 4
        if len(lista_tiempos) != esperado or len(set(lista_tiempos)) != 1:
            inconsistentes.append((clave, lista_tiempos, esperado))
    if inconsistentes:
        lineas.append(
            f"\n⚠️ {len(inconsistentes)} arista(s) sin el número de filas esperado o con `tiempo_recorrer` "
            "inconsistente entre sus filas:\n"
        )
        for (a, b), lista_tiempos, esperado in inconsistentes:
            lineas.append(f"  - {nombres.get(a, a)} — {nombres.get(b, b)}: {lista_tiempos} (esperado {esperado} filas)\n")
    else:
        lineas.append(
            "- Todas las aristas tienen el número de filas esperado (4 para las originales, 2 para las "
            "agregadas por `db/03`) con el mismo `tiempo_recorrer` en ambos sentidos. ✅\n"
        )

    lineas.append("\n### Aristas con `tiempo_recorrer` >= 5 min (esperado: ninguna)\n")
    lentas = [(clave, lista_tiempos[0]) for clave, lista_tiempos in tiempos_por_par.items() if lista_tiempos[0] >= 5]
    lentas.sort(key=lambda x: -x[1])
    if not lentas:
        lineas.append("Ninguna. ✅\n")
    else:
        lineas.append("| nodo A | nodo B | tiempo_recorrer (min) |\n|---|---|---|\n")
        for (a, b), t in lentas:
            lineas.append(f"| {nombres.get(a, a)} | {nombres.get(b, b)} | {t} |\n")

    return lineas


def seccion_correcciones(cur):
    cur.execute("SELECT id, nombre, latitud, longitud FROM atracciones")
    por_nombre = {r[1]: r for r in cur.fetchall()}

    lineas = ["\n## 8. Correcciones de datos (`db/03-correccion-conexiones.sql`)\n"]
    lineas.append(
        "`scrapper.cpp` **conserva la versión original** de `conexiones_manuales` sin modificar (invariante "
        "del proyecto). La corrección se aplica como una migración posterior e idempotente sobre "
        "`conexiones_parques`, ejecutada por `db/03-correccion-conexiones.sql` tras `01-init.sql` y "
        "`02-seed.sql`.\n"
    )
    lineas.append(
        "\n**Problema detectado:** en `conexiones_manuales`, Mickey’s PhilharMagic está conectado con Dumbo "
        "the Flying Elephant y Peter Pan's Flight (Fantasyland), pero su ubicación real (API y OSM) está en "
        "Discoveryland. Esto generaba dos aristas (~385 m y ~428 m, 5 min) que cruzaban el parque y "
        "sobreestimaban `d_walk` hacia Discoveryland.\n"
    )

    lineas.append("\n### Aristas eliminadas\n")
    lineas.append("| nodo A | nodo B |\n|---|---|\n")
    for a, b in ARISTAS_ELIMINADAS_03:
        lineas.append(f"| {a} | {b} |\n")

    lineas.append(
        "\n### Aristas agregadas (distancia Haversine recalculada y `tiempo_recorrer` vigente en la BD)\n"
    )
    lineas.append("| nodo A | nodo B | distancia (m) | tiempo_recorrer (min) |\n|---|---|---|---|\n")
    for a, b in ARISTAS_AGREGADAS_03:
        fila_a, fila_b = por_nombre.get(a), por_nombre.get(b)
        dist_str, tiempo_str = "—", "—"
        if fila_a and fila_b and fila_a[2] is not None and fila_b[2] is not None:
            dist = haversine_m(fila_a[2], fila_a[3], fila_b[2], fila_b[3])
            dist_str = f"{dist:.0f}"
        if fila_a and fila_b:
            cur.execute(
                "SELECT tiempo_recorrer FROM conexiones_parques WHERE atraccion_1_id = %s AND atraccion_2_id = %s",
                (fila_a[0], fila_b[0]),
            )
            fila_t = cur.fetchone()
            if fila_t:
                tiempo_str = str(fila_t[0])
        lineas.append(f"| {a} | {b} | {dist_str} | {tiempo_str} |\n")

    lineas.append(
        "\n`tiempo_recorrer` se calcula con la misma regla que `scrapper.cpp`: "
        "`max(1, round(haversine_m / 80))` (80 m/min).\n"
    )

    return lineas


def main():
    conn = conectar()
    cur = conn.cursor()

    reporte = [f"# Reporte de calidad de datos\n\nGenerado: {date.today().isoformat()}\n"]

    lineas, n_atr, n_con, n_esp = seccion_conteos(cur)
    reporte += lineas

    lineas, nodos = seccion_nodos_entrada(cur)
    reporte += lineas

    reporte += seccion_atracciones_fuera_del_grafo(cur, nodos)
    reporte += seccion_nulos(cur)
    reporte += seccion_cruce_osm(cur)

    lineas, fechas = seccion_fechas(cur, nodos)
    reporte += lineas

    reporte += seccion_fechas_detalle(cur, nodos, fechas)

    reporte += seccion_grafo(cur)
    reporte += seccion_correcciones(cur)

    cur.close()
    conn.close()

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("".join(reporte))

    print(f"Reporte escrito en {REPORT_PATH}")


if __name__ == "__main__":
    main()
