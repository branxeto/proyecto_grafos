"""API HTTP de la demo: GET /api/health, GET /api/park y POST /api/route.

El contrato de datos es el de design/claude-design-export/README.md §3, más los campos
añadidos en esta fase: `tipo` en los nodos y `inicio_juego`, `salida`, `sin_dato_espera`,
`resoluciones_milp`, `gap_min` en la ruta.

No se habilita CORS: el frontend consume la API a través del proxy de Vite.
"""
import dataclasses
import functools
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from api import config, datos, planificador

app = FastAPI(
    title="Ruta Óptima — API",
    description="Optimización de rutas en Disneyland Park (París). Proyecto académico UDP.",
    version="1.0.0",
)

ZONAS_VALIDAS = Literal[
    "Main Street U.S.A.", "Frontierland", "Adventureland", "Fantasyland", "Discoveryland"
]


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
class Salud(BaseModel):
    ok: bool
    db: str


class FechaHorario(BaseModel):
    fecha: str
    apertura: str
    cierre: str


class Parque(BaseModel):
    nombre: str
    ubicacion: str
    entrada_id: str


class Nodo(BaseModel):
    id: str
    nombre: str
    zona: ZONAS_VALIDAS
    lat: float
    lon: float
    x: float
    y: float
    es_entrada: bool
    sin_dato_espera: bool
    esperas: dict[str, int]
    tipo: Literal["entrada", "estacion", "atraccion"]


class Arista(BaseModel):
    a: str
    b: str
    minutos: int


class Park(BaseModel):
    parque: Parque
    fechas: list[FechaHorario]
    nodos: list[Nodo]
    aristas: list[Arista]


class RouteRequest(BaseModel):
    fecha: str = Field(..., examples=["2026-11-02"])
    hora_inicio: str = Field(..., examples=["10:00"])
    seleccion: list[str] = Field(..., min_length=1, max_length=planificador.MAX_SELECCION)


class ItinerarioItem(BaseModel):
    orden: int
    id: str
    nombre: str
    desde_id: str
    llegada: str
    inicio_juego: str
    salida: str
    caminata_min: int
    espera_min: int
    duracion_min: int
    acumulado_min: int
    sin_dato_espera: bool


class Tramo(BaseModel):
    desde: str
    hacia: str
    minutos: int


class Descartada(BaseModel):
    id: str
    nombre: str


class RouteResponse(BaseModel):
    estado: Literal["ok", "parcial", "sin_tiempo", "hora_invalida"]
    mensaje: str
    t_max_min: Optional[int]
    tiempo_total_min: int
    calculo_ms: int
    resoluciones_milp: int
    gap_min: int
    itinerario: list[ItinerarioItem]
    tramos: list[Tramo]
    descartadas: list[Descartada]


# ---------------------------------------------------------------------------
# GET /api/park
# ---------------------------------------------------------------------------
def _zona_por_nombre():
    """Invierte config.ZONAS y comprueba que ningún nombre esté en dos zonas."""
    mapa = {}
    for zona, nombres in config.ZONAS.items():
        for nombre in nombres:
            if nombre in mapa:
                raise ValueError(f"'{nombre}' aparece en más de una zona ({mapa[nombre]} y {zona})")
            mapa[nombre] = zona
    return mapa


def _tipo(id_nodo, nombre):
    if id_nodo == config.ID_ENTRADA:
        return "entrada"
    if "Disneyland Railroad" in nombre:
        return "estacion"
    return "atraccion"


@functools.lru_cache(maxsize=1)
def construir_park():
    """Arma el contrato de GET /api/park desde la BD. Cacheado en memoria por proceso."""
    crudo = datos.cargar_park()
    zona_por_nombre = _zona_por_nombre()

    nombres_reales = {n["nombre"] for n in crudo["nodos"]}
    sin_zona = sorted(nombres_reales - set(zona_por_nombre))
    if sin_zona:
        raise ValueError(f"Nodos del grafo sin zona asignada: {sin_zona}")
    inexistentes = sorted(set(zona_por_nombre) - nombres_reales)
    if inexistentes:
        raise ValueError(f"Nombres en ZONAS que no son nodos del grafo: {inexistentes}")

    nodos = []
    for n in crudo["nodos"]:
        esperas = crudo["esperas"].get(n["id"], {})
        nodos.append(
            {
                "id": n["id"],
                "nombre": n["nombre"],
                "zona": zona_por_nombre[n["nombre"]],
                "lat": n["lat"],
                "lon": n["lon"],
                # Encuadre del mapa (viewBox 0 0 737 757): W/E en x, N/S en y.
                "x": round((n["lon"] - config.X0) / (config.X1 - config.X0), 4),
                "y": round((config.Y0 - n["lat"]) / (config.Y0 - config.Y1), 4),
                "es_entrada": n["id"] == config.ID_ENTRADA,
                "sin_dato_espera": len(esperas) == 0,
                "esperas": esperas,
                "tipo": _tipo(n["id"], n["nombre"]),
            }
        )

    return {
        "parque": dict(config.PARQUE),
        "fechas": [
            {"fecha": fecha, "apertura": apertura, "cierre": cierre}
            for fecha, (apertura, cierre) in sorted(config.HORARIOS.items())
        ],
        "nodos": nodos,
        "aristas": crudo["aristas"],
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health", response_model=Salud)
def health():
    with datos.cursor() as cur:
        cur.execute("SELECT current_setting('server_version')")
        version = cur.fetchone()[0]
    # current_setting devuelve "16.13 (Debian …)"; nos queda solo el número.
    return {"ok": True, "db": f"PostgreSQL {version.split()[0]}"}


@app.get("/api/park", response_model=Park)
def park():
    return construir_park()


@app.post("/api/route", response_model=RouteResponse)
def route(peticion: RouteRequest):
    try:
        respuesta = planificador.planificar(
            peticion.fecha, peticion.hora_inicio, peticion.seleccion
        )
    except planificador.ErrorValidacion as e:
        raise HTTPException(status_code=422, detail=e.detalle)
    return dataclasses.asdict(respuesta)
