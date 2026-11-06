"""Genera mocks estáticos del contrato de API (GET /api/park, POST /api/route) en data/mock/,
a partir de datos reales de la BD y de main.resolver_recorrido_disney (sin modificar main.py
ni la BD: solo lectura).
"""
import contextlib
import io
import json
import os
import re
import sys
import time

import psycopg2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main  # noqa: E402

OUT_DIR = "data/mock"
ID_ENTRADA = "0d9296c0-a76c-4578-b0f9-2ff4b4e385b5"

CONN_PARAMS = dict(host="localhost", port=5432, dbname="parque_atracciones", user="usuario", password="usuario")

X0, X1 = 2.7705, 2.7812
Y0, Y1 = 48.8762, 48.8690

FECHAS = [
    {"fecha": "2026-11-01", "apertura": "09:30", "cierre": "22:00"},
    {"fecha": "2026-11-02", "apertura": "09:30", "cierre": "21:00"},
    {"fecha": "2026-11-03", "apertura": "09:30", "cierre": "21:00"},
    {"fecha": "2026-11-04", "apertura": "09:30", "cierre": "21:00"},
    {"fecha": "2026-11-05", "apertura": "09:30", "cierre": "21:00"},
]
FECHAS_PERMITIDAS = {f["fecha"] for f in FECHAS}

ZONAS = {
    "Main Street U.S.A.": [
        "Disneyland Railroad Main Street Station", "Horse-Drawn Streetcars", "Main Street Vehicles",
    ],
    "Frontierland": [
        "Big Thunder Mountain", "Phantom Manor", "Thunder Mesa Riverboat Landing",
        "Rustler Roundup Shootin' Gallery", "Frontierland Playground",
        "Disneyland Railroad Frontierland Depot",
    ],
    "Adventureland": [
        "Indiana Jones™ and the Temple of Peril", "Pirates of the Caribbean", "Pirate Galleon",
        "Pirates' Beach", "Adventure Isle", "La Cabane des Robinson", "Le Passage Enchanté d'Aladdin",
    ],
    "Fantasyland": [
        "La Galerie de la Belle au Bois Dormant", "La Tanière du Dragon", "Le Carrousel de Lancelot",
        "Blanche-Neige et les Sept Nains®", "Les Voyages de Pinocchio", "Peter Pan's Flight",
        "Dumbo the Flying Elephant", "Alice's Curious Labyrinth", "Mad Hatter's Tea Cups",
        "Casey Jr. – le Petit Train du Cirque", "Le Pays des Contes de Fées, presented by Vittel",
        "\"it's a small world\"", "Disneyland Railroad Fantasyland Station",
    ],
    "Discoveryland": [
        "Star Wars Hyperspace Mountain", "Buzz Lightyear Laser Blast", "Orbitron®",
        "Les Mystères du Nautilus", "Star Tours: The Adventures Continue*",
        "Autopia, presented by Avis", "Mickey’s PhilharMagic",
        "Disneyland Railroad Discoveryland Station",
    ],
}


def conectar():
    return psycopg2.connect(**CONN_PARAMS)


def cargar_nodos(cur):
    cur.execute(
        "WITH nodos AS ("
        "  SELECT DISTINCT atraccion_1_id AS id FROM conexiones_parques"
        "  UNION SELECT DISTINCT atraccion_2_id FROM conexiones_parques"
        ") SELECT a.id, a.nombre, a.latitud, a.longitud "
        "FROM nodos n JOIN atracciones a ON a.id = n.id ORDER BY a.nombre"
    )
    filas = cur.fetchall()

    nombre_a_zona = {}
    for zona, nombres_zona in ZONAS.items():
        for nombre in nombres_zona:
            if nombre in nombre_a_zona:
                raise ValueError(f"'{nombre}' aparece en más de una zona ({nombre_a_zona[nombre]} y {zona})")
            nombre_a_zona[nombre] = zona

    nombres_reales = {nombre for _, nombre, _, _ in filas}
    nombres_en_zonas = set(nombre_a_zona)

    inexistentes = nombres_en_zonas - nombres_reales
    if inexistentes:
        raise ValueError(f"Nombres en ZONAS que no corresponden a ningún nodo del grafo: {sorted(inexistentes)}")

    sin_zona = nombres_reales - nombres_en_zonas
    if sin_zona:
        raise ValueError(f"Nodos del grafo sin zona asignada: {sorted(sin_zona)}")

    nodos = []
    for id_, nombre, lat, lon in filas:
        x = round((lon - X0) / (X1 - X0), 4)
        y = round((Y0 - lat) / (Y0 - Y1), 4)
        nodos.append(
            {
                "id": id_,
                "nombre": nombre,
                "zona": nombre_a_zona[nombre],
                "lat": lat,
                "lon": lon,
                "x": x,
                "y": y,
                "es_entrada": id_ == ID_ENTRADA,
            }
        )
    return nodos


def cargar_esperas(cur, ids):
    cur.execute(
        "SELECT atraccion_id, dia, tiempo_espera_minutos FROM tiempos_espera "
        "WHERE dia = ANY(%s::date[])",
        (list(FECHAS_PERMITIDAS),),
    )
    por_nodo = {id_: {} for id_ in ids}
    for atraccion_id, dia, minutos in cur.fetchall():
        if atraccion_id in por_nodo:
            por_nodo[atraccion_id][dia.isoformat()] = minutos
    return por_nodo


def cargar_aristas(cur):
    cur.execute("SELECT atraccion_1_id, atraccion_2_id, tiempo_recorrer FROM conexiones_parques")
    vistas = {}
    for a, b, t in cur.fetchall():
        clave = tuple(sorted((a, b)))
        vistas[clave] = t
    return [{"a": a, "b": b, "minutos": t} for (a, b), t in sorted(vistas.items())]


def construir_park_json(cur):
    nodos = cargar_nodos(cur)
    esperas_por_nodo = cargar_esperas(cur, [n["id"] for n in nodos])
    aristas = cargar_aristas(cur)

    nodos_json = []
    for n in nodos:
        esperas = esperas_por_nodo.get(n["id"], {})
        nodos_json.append(
            {
                "id": n["id"],
                "nombre": n["nombre"],
                "zona": n["zona"],
                "lat": n["lat"],
                "lon": n["lon"],
                "x": n["x"],
                "y": n["y"],
                "es_entrada": n["es_entrada"],
                "sin_dato_espera": len(esperas) == 0,
                "esperas": esperas,
            }
        )

    return {
        "parque": {
            "nombre": "Disneyland Park",
            "ubicacion": "Marne-la-Vallée, Francia",
            "entrada_id": ID_ENTRADA,
        },
        "fechas": FECHAS,
        "nodos": nodos_json,
        "aristas": aristas,
    }


# ---------------------------------------------------------------------------
# POST /api/route: ejecuta main.resolver_recorrido_disney capturando su stdout
# ---------------------------------------------------------------------------

PATRON_HEADER = re.compile(r"=== ITINERARIO ÓPTIMO \(([\d-]+)\) \| Límite: (\d+) min ===")
PATRON_PASO = re.compile(
    r"\n(\d+)\. Ir a: (.+?) \(([0-9a-fA-F-]+)\)\n"
    r"   - Caminata: (\d+) min\n"
    r"   - Fila estimada: (\d+) min\n"
    r"   - Duración juego: (\d+) min\n"
    r"   - Tiempo total acumulado: (\d+) min\n"
)
PATRON_FOOTER = re.compile(
    r"Total atracciones disfrutadas: (\d+)\n"
    r"Tiempo total utilizado: (\d+) / (\d+) min"
)


def hora_a_minutos(hora):
    h, m = hora.split(":")
    return int(h) * 60 + int(m)


def minutos_a_hora(minutos_desde_medianoche):
    h = (minutos_desde_medianoche // 60) % 24
    m = minutos_desde_medianoche % 60
    return f"{h:02d}:{m:02d}"


def ejecutar_resolver(fecha, t_max, seleccion):
    buf = io.StringIO()
    inicio = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        main.resolver_recorrido_disney(
            fecha_visita=fecha,
            tiempo_max_minutos=t_max,
            id_entrada=ID_ENTRADA,
            atracciones_prioritarias=list(seleccion),
            perfil_filtro="__NINGUNO__",
        )
    calculo_ms = round((time.perf_counter() - inicio) * 1000)
    return buf.getvalue(), calculo_ms


def parsear_stdout(stdout):
    if not PATRON_HEADER.search(stdout):
        return None

    pasos = []
    for orden, nombre, id_, caminata, espera, duracion, acumulado in PATRON_PASO.findall(stdout):
        pasos.append(
            {
                "orden": int(orden),
                "nombre": nombre,
                "id": id_,
                "caminata_min": int(caminata),
                "espera_min": int(espera),
                "duracion_min": int(duracion),
                "acumulado_min": int(acumulado),
            }
        )

    m = PATRON_FOOTER.search(stdout)
    total_atracciones = int(m.group(1))
    tiempo_total_min = int(m.group(2))
    t_max_stdout = int(m.group(3))
    return pasos, total_atracciones, tiempo_total_min, t_max_stdout


def construir_itinerario(pasos, hora_inicio):
    hora_inicio_min = hora_a_minutos(hora_inicio)
    itinerario = []
    tramos = []
    desde_id = ID_ENTRADA
    for paso in pasos:
        llegada_min = hora_inicio_min + paso["acumulado_min"] - paso["duracion_min"]
        itinerario.append(
            {
                "orden": paso["orden"],
                "id": paso["id"],
                "nombre": paso["nombre"],
                "desde_id": desde_id,
                "llegada": minutos_a_hora(llegada_min),
                "caminata_min": paso["caminata_min"],
                "espera_min": paso["espera_min"],
                "duracion_min": paso["duracion_min"],
                "acumulado_min": paso["acumulado_min"],
            }
        )
        tramos.append({"desde": desde_id, "hacia": paso["id"], "minutos": paso["caminata_min"]})
        desde_id = paso["id"]
    return itinerario, tramos


def minutos_cierre(fecha, hora_inicio):
    info = next(f for f in FECHAS if f["fecha"] == fecha)
    return hora_a_minutos(info["cierre"]) - hora_a_minutos(hora_inicio), info


def resolver_ruta(fecha, hora_inicio, seleccion_ids, nombres):
    """Resuelve /api/route completo, aplicando la validación de horario y,
    si es necesario, recortando la selección desde el final hasta hallar una
    solución factible (estado 'parcial')."""
    info_fecha = next((f for f in FECHAS if f["fecha"] == fecha), None)
    if info_fecha is None:
        raise ValueError(f"Fecha fuera de catálogo de mocks: {fecha}")

    apertura_min = hora_a_minutos(info_fecha["apertura"])
    cierre_min = hora_a_minutos(info_fecha["cierre"])
    hora_inicio_min = hora_a_minutos(hora_inicio)

    if not (apertura_min <= hora_inicio_min < cierre_min):
        return {
            "estado": "hora_invalida",
            "mensaje": (
                f"La hora de inicio ({hora_inicio}) está fuera del horario de apertura del parque "
                f"el {fecha} ({info_fecha['apertura']}–{info_fecha['cierre']})."
            ),
            "t_max_min": None,
            "tiempo_total_min": 0,
            "calculo_ms": 0,
            "itinerario": [],
            "tramos": [],
            "descartadas": [],
        }

    t_max = cierre_min - hora_inicio_min

    seleccion_actual = list(seleccion_ids)
    descartados_ids = []
    resultado_parseado = None
    calculo_ms_total = 0
    while seleccion_actual:
        stdout, calculo_ms = ejecutar_resolver(fecha, t_max, seleccion_actual)
        calculo_ms_total = calculo_ms
        parseo = parsear_stdout(stdout)
        if parseo is not None:
            resultado_parseado = parseo
            break
        descartados_ids.append(seleccion_actual.pop())

    if resultado_parseado is None:
        return {
            "estado": "sin_tiempo",
            "mensaje": "No fue posible incluir ninguna atracción de la selección dentro del tiempo disponible.",
            "t_max_min": t_max,
            "tiempo_total_min": 0,
            "calculo_ms": calculo_ms_total,
            "itinerario": [],
            "tramos": [],
            "descartadas": [{"id": i, "nombre": nombres.get(i, i)} for i in descartados_ids],
        }

    pasos, total_atracciones, tiempo_total_min, _ = resultado_parseado
    itinerario, tramos = construir_itinerario(pasos, hora_inicio)
    descartadas = [{"id": i, "nombre": nombres.get(i, i)} for i in descartados_ids]

    if descartadas:
        estado = "parcial"
        mensaje = (
            f"{len(descartadas)} atracción(es) no cupieron en el tiempo disponible ({t_max} min) "
            "y fueron descartadas."
        )
    else:
        estado = "ok"
        mensaje = (
            f"Itinerario calculado con éxito: {total_atracciones} atracciones en "
            f"{tiempo_total_min} de {t_max} min disponibles."
        )

    return {
        "estado": estado,
        "mensaje": mensaje,
        "t_max_min": t_max,
        "tiempo_total_min": tiempo_total_min,
        "calculo_ms": calculo_ms_total,
        "itinerario": itinerario,
        "tramos": tramos,
        "descartadas": descartadas,
    }


def main_export():
    os.makedirs(OUT_DIR, exist_ok=True)
    conn = conectar()
    cur = conn.cursor()

    park = construir_park_json(cur)
    with open(os.path.join(OUT_DIR, "park.json"), "w", encoding="utf-8") as f:
        json.dump(park, f, ensure_ascii=False, indent=2)

    cur.execute("SELECT id, nombre FROM atracciones")
    nombres = dict(cur.fetchall())
    nombre_a_id = {v: k for k, v in nombres.items()}

    def ids_de(nombres_lista):
        return [nombre_a_id[n] for n in nombres_lista]

    escenarios = {
        "route_ok.json": {
            "fecha": "2026-11-01",
            "hora_inicio": "10:00",
            "seleccion_nombres": [
                "Horse-Drawn Streetcars",
                "Big Thunder Mountain",
                "Thunder Mesa Riverboat Landing",
                "Pirates of the Caribbean",
                "Adventure Isle",
                "Peter Pan's Flight",
                "\"it's a small world\"",
                "Star Wars Hyperspace Mountain",
            ],
        },
        "route_parcial.json": {
            "fecha": "2026-11-02",
            "hora_inicio": "19:00",
            "seleccion_nombres": [
                "Horse-Drawn Streetcars",
                "Big Thunder Mountain",
                "Phantom Manor",
                "Pirates of the Caribbean",
                "Indiana Jones™ and the Temple of Peril",
                "Peter Pan's Flight",
                "\"it's a small world\"",
                "Star Wars Hyperspace Mountain",
                "Buzz Lightyear Laser Blast",
                "Orbitron®",
            ],
        },
        "route_hora_invalida.json": {
            "fecha": "2026-11-01",
            "hora_inicio": "05:00",
            "seleccion_nombres": [
                "Horse-Drawn Streetcars",
                "Big Thunder Mountain",
                "Pirates of the Caribbean",
            ],
        },
    }

    for archivo, cfg in escenarios.items():
        seleccion_ids = ids_de(cfg["seleccion_nombres"])
        resultado = resolver_ruta(cfg["fecha"], cfg["hora_inicio"], seleccion_ids, nombres)
        resultado["_request"] = {
            "fecha": cfg["fecha"],
            "hora_inicio": cfg["hora_inicio"],
            "seleccion": seleccion_ids,
        }
        with open(os.path.join(OUT_DIR, archivo), "w", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)
        print(f"{archivo}: estado={resultado['estado']} descartadas={len(resultado['descartadas'])}")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main_export()
