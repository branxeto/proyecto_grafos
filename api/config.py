"""Configuración del backend: conexión a PostgreSQL, constantes del modelo,
horarios oficiales del parque y metadatos de presentación (zonas, encuadre del mapa).

Las zonas y el encuadre se movieron tal cual desde scripts/exportar_mocks.py para que
GET /api/park (Fase 3) y los mocks usen una sola fuente.
"""
import os
from urllib.parse import parse_qs, urlsplit

# ---------------------------------------------------------------------------
# Base de datos
#   - DATABASE_URL (producción, Supabase): tiene prioridad. Si la URL no fija sslmode,
#     se fuerza sslmode=require.
#   - Si no existe: variables PG_* con los valores del contenedor postgres_grafos.
# El dict se pasa tal cual a psycopg2.connect(**DB).
# ---------------------------------------------------------------------------
def _config_db():
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        db = {"dsn": url}
        if "sslmode" not in parse_qs(urlsplit(url).query):
            db["sslmode"] = "require"
        return db
    return {
        "host": os.environ.get("PG_HOST", "localhost"),
        "port": int(os.environ.get("PG_PORT", "5432")),
        "dbname": os.environ.get("PG_DBNAME", "parque_atracciones"),
        "user": os.environ.get("PG_USER", "usuario"),
        "password": os.environ.get("PG_PASSWORD", "usuario"),
    }


DB = _config_db()

# ---------------------------------------------------------------------------
# Constantes del modelo (invariante 1 de CLAUDE.md: no modificar)
# ---------------------------------------------------------------------------
ID_ENTRADA = "0d9296c0-a76c-4578-b0f9-2ff4b4e385b5"  # Disneyland Railroad Main Street Station
DURACION_ESTANDAR_JUEGO = 3  # Minutos

# ---------------------------------------------------------------------------
# OP con puntajes (Fase 3a)
#   - OP_TIME_LIMIT_S: límite de HiGHS en segundos para los cálculos EN VIVO de
#     POST /api/route (factor CPU Vercel/local medido ≈ 2,25).
#   - DIR_PRECALCULO: JSON del perfil "por_defecto" generados por scripts/precalcular_op.py.
# ---------------------------------------------------------------------------
OP_TIME_LIMIT_S = float(os.environ.get("OP_TIME_LIMIT_S", "20"))
DIR_PRECALCULO = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "precalculo"
)

# ---------------------------------------------------------------------------
# Horarios oficiales por fecha: fecha -> (apertura, cierre)
# 2026-11-06 queda excluida (día incompleto en los datos).
# ---------------------------------------------------------------------------
HORARIOS = {
    "2026-11-01": ("09:30", "22:00"),
    "2026-11-02": ("09:30", "21:00"),
    "2026-11-03": ("09:30", "21:00"),
    "2026-11-04": ("09:30", "21:00"),
    "2026-11-05": ("09:30", "21:00"),
}

# ---------------------------------------------------------------------------
# Presentación (GET /api/park)
# ---------------------------------------------------------------------------
PARQUE = {
    "nombre": "Disneyland Park",
    "ubicacion": "Marne-la-Vallée, Francia",
    "entrada_id": ID_ENTRADA,
}

# Encuadre del mapa (mapa-parque.svg, viewBox 0 0 737 757): W, E, N, S
X0, X1 = 2.7705, 2.7812
Y0, Y1 = 48.8762, 48.8690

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
