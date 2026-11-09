"""Acceso de SOLO LECTURA a PostgreSQL.

Las consultas del algoritmo (cargar_atracciones / cargar_conexiones) son las mismas de
main.py, copiadas literalmente. En particular NO se añade ORDER BY: el orden de filas de
`atracciones` fija el orden de `juegos_candidatos` y con él los índices de variables del
MILP, así que cambiarlo podría hacer que HiGHS devuelva otro óptimo alternativo y rompería
la línea base de reports/prueba_main.txt.
"""
import contextlib

import psycopg2

from api import config

QUERY_ATRACCIONES = """
                    SELECT a.id, a.nombre, a.entityType, COALESCE(te.tiempo_espera_minutos, 0)
                    FROM atracciones a
                    LEFT JOIN tiempos_espera te
                        ON a.id = te.atraccion_id AND te.dia = %s
                """

QUERY_CONEXIONES = "SELECT atraccion_1_id, atraccion_2_id, tiempo_recorrer FROM conexiones_parques"

QUERY_NODOS = (
    "WITH nodos AS ("
    "  SELECT DISTINCT atraccion_1_id AS id FROM conexiones_parques"
    "  UNION SELECT DISTINCT atraccion_2_id FROM conexiones_parques"
    ") SELECT a.id, a.nombre, a.latitud, a.longitud "
    "FROM nodos n JOIN atracciones a ON a.id = n.id ORDER BY a.nombre"
)

QUERY_ESPERAS = (
    "SELECT atraccion_id, dia, tiempo_espera_minutos FROM tiempos_espera "
    "WHERE dia = ANY(%s::date[])"
)


def conectar():
    return psycopg2.connect(**config.DB)


@contextlib.contextmanager
def cursor(cur=None):
    """Reutiliza un cursor existente o abre (y cierra) una conexión propia."""
    if cur is not None:
        yield cur
        return
    with contextlib.closing(conectar()) as conn:
        with conn.cursor() as nuevo:
            yield nuevo


def cargar_atracciones(fecha_visita, cur=None):
    """Filas (id, nombre, entityType, espera) con la espera del día pedido (0 si no hay)."""
    with cursor(cur) as cur_:
        cur_.execute(QUERY_ATRACCIONES, (fecha_visita,))
        return cur_.fetchall()


def cargar_conexiones(cur=None):
    """Filas (atraccion_1_id, atraccion_2_id, tiempo_recorrer) del grafo peatonal."""
    with cursor(cur) as cur_:
        cur_.execute(QUERY_CONEXIONES)
        return cur_.fetchall()


def cargar_park(cur=None):
    """Datos crudos del parque para GET /api/park.

    Devuelve {"nodos": [{id, nombre, lat, lon}], "esperas": {id: {fecha: minutos}},
    "aristas": [{a, b, minutos}]} con los nodos ordenados por nombre, las esperas
    limitadas a las fechas de config.HORARIOS y las aristas deduplicadas (no dirigidas).
    El encuadre a x,y, la zona y el tipo se arman en api/app.py.
    """
    with cursor(cur) as cur_:
        cur_.execute(QUERY_NODOS)
        nodos = [
            {"id": id_, "nombre": nombre, "lat": lat, "lon": lon}
            for id_, nombre, lat, lon in cur_.fetchall()
        ]

        ids = {n["id"] for n in nodos}
        cur_.execute(QUERY_ESPERAS, (sorted(config.HORARIOS),))
        esperas = {id_: {} for id_ in ids}
        for atraccion_id, dia, minutos in cur_.fetchall():
            if atraccion_id in esperas:
                esperas[atraccion_id][dia.isoformat()] = minutos

        cur_.execute(QUERY_CONEXIONES)
        vistas = {}
        for a, b, minutos in cur_.fetchall():
            vistas[tuple(sorted((a, b)))] = minutos
        aristas = [{"a": a, "b": b, "minutos": m} for (a, b), m in sorted(vistas.items())]

    return {"nodos": nodos, "esperas": esperas, "aristas": aristas}


def ids_con_espera(fecha, cur=None):
    """Ids con fila propia en tiempos_espera para esa fecha.

    Hace falta porque QUERY_ATRACCIONES aplica COALESCE(..., 0) y confunde «0 minutos de
    fila» con «sin registro»; el frontend necesita distinguirlos (sin_dato_espera).
    """
    with cursor(cur) as cur_:
        cur_.execute("SELECT atraccion_id FROM tiempos_espera WHERE dia = %s", (fecha,))
        return {fila[0] for fila in cur_.fetchall()}
