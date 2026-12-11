"""API HTTP de la demo: GET /api/health, GET /api/park, GET /api/perfiles y POST /api/route.

El contrato de GET /api/park es el de design/claude-design-export/README.md §3 más `tipo` en
los nodos (regresión fija en tests/fixtures/park_snapshot.json).

POST /api/route (Fase 3a) resuelve el OP con puntajes (api/planificador.planificar_op):
  1. perfil "por_defecto" (o ausente) sin `puntajes` → respuesta PRECALCULADA de
     data/precalculo (scripts/precalcular_op.py, F0 sin límite) con metodo "precalculado".
     Los minutos se redondean HACIA ARRIBA al múltiplo de 5 (nunca hacia abajo: daría un
     T_max mayor que el real) y el redondeo se indica en `mensaje`;
  2. si no, caché en memoria (LRU de 256) por (fecha, hora, puntajes efectivos);
  3. si no, cálculo EN VIVO con time_limit = config.OP_TIME_LIMIT_S, con un límite por IP
     best-effort (1 cálculo concurrente y 30 por hora → 429). Solo cuentan los cálculos
     en vivo.
`seleccion` (contrato viejo) → 422.

No se habilita CORS: el frontend consume la API a través del proxy de Vite.
"""
import collections
import copy
import functools
import json
import os
import threading
import time
from typing import Any, Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from api import config, datos, perfiles, planificador
from api.candidatas import tipo_nodo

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
    perfil: Optional[str] = Field(None, examples=["joven"])
    # Any (no int) para que 2.5 o true lleguen a la validación propia (422) en vez de que
    # pydantic los convierta.
    puntajes: Optional[dict[str, Any]] = None
    # Contrato viejo: si viene, 422.
    seleccion: Any = None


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
    puntaje: int


class Tramo(BaseModel):
    desde: str
    hacia: str
    minutos: int


class NoIncluida(BaseModel):
    id: str
    nombre: str
    puntaje: int


class Excluida(BaseModel):
    id: str
    nombre: str
    motivo: Literal["estacion", "sin_dato_espera", "puntaje_cero"]


class RouteResponse(BaseModel):
    estado: Literal["ok", "sin_tiempo", "sin_candidatas", "hora_invalida"]
    mensaje: str
    fecha: str
    hora_inicio: str
    perfil: str
    t_max_min: Optional[int]
    tiempo_total_min: int
    puntaje_total: int
    n_candidatas: int
    n_visitadas: int
    calculo_ms: int
    metodo: Optional[Literal["milp", "milp_limite", "voraz", "precalculado"]]
    optimo_verificado: Optional[bool]
    brecha_puntos: Optional[int]
    itinerario: list[ItinerarioItem]
    tramos: list[Tramo]
    no_incluidas: list[NoIncluida]
    excluidas: list[Excluida]


class PerfilInfo(BaseModel):
    id: str
    nombre: str


class Perfiles(BaseModel):
    perfiles: list[PerfilInfo]
    categorias: dict[str, Literal["infantil", "familiar", "adrenalina"]]
    puntajes: dict[str, dict[str, int]]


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
                "tipo": tipo_nodo(n["id"], n["nombre"]),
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


@app.get("/api/perfiles", response_model=Perfiles)
def obtener_perfiles():
    return {
        "perfiles": [{"id": k, "nombre": v["nombre"]} for k, v in perfiles.PERFILES.items()],
        "categorias": dict(perfiles.CATEGORIAS),
        "puntajes": {k: perfiles.puntajes_base(k) for k in perfiles.PERFILES},
    }


# ---------------------------------------------------------------------------
# POST /api/route: precálculo, caché y límite por IP
# ---------------------------------------------------------------------------
PASO_PRECALCULO_MIN = 5
MAX_CACHE = 256
LIMITE_CONCURRENTE = 1
LIMITE_POR_HORA = 30
VENTANA_S = 3600


@functools.lru_cache(maxsize=16)
def cargar_precalculo(directorio, fecha):
    """`resultados` de op_por_defecto_<fecha>.json ({"HH:MM": respuesta}); {} si no existe.
    Se lee una vez por proceso."""
    ruta = os.path.join(directorio, f"op_por_defecto_{fecha}.json")
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as f:
        return json.load(f).get("resultados", {})


def respuesta_precalculada(guardada, hora_pedida, hora_clave, inicio):
    """Copia de la respuesta precalculada con metodo "precalculado". Si la hora se redondeó
    hacia arriba, `hora_inicio` es la redondeada (el itinerario está calculado desde ella) y
    `mensaje` lo indica."""
    respuesta = copy.deepcopy(guardada)
    respuesta["metodo"] = "precalculado"
    respuesta["hora_inicio"] = hora_clave
    if hora_clave != hora_pedida:
        respuesta["mensaje"] += (
            f" Hora de inicio redondeada hacia arriba de {hora_pedida} a {hora_clave} "
            "(rutas precalculadas cada 5 min)."
        )
    respuesta["calculo_ms"] = round((time.perf_counter() - inicio) * 1000)
    return respuesta


class CacheLRU:
    """Caché en memoria por proceso, con tope de entradas y acceso seguro entre hilos."""

    def __init__(self, maximo):
        self.maximo = maximo
        self._datos = collections.OrderedDict()
        self._lock = threading.Lock()

    def obtener(self, clave):
        with self._lock:
            if clave not in self._datos:
                return None
            self._datos.move_to_end(clave)
            return copy.deepcopy(self._datos[clave])

    def guardar(self, clave, valor):
        with self._lock:
            self._datos[clave] = copy.deepcopy(valor)
            self._datos.move_to_end(clave)
            while len(self._datos) > self.maximo:
                self._datos.popitem(last=False)

    def limpiar(self):
        with self._lock:
            self._datos.clear()

    def __len__(self):
        return len(self._datos)


class LimitadorIP:
    """Límite best-effort por IP y por proceso: LIMITE_CONCURRENTE cálculos a la vez y
    LIMITE_POR_HORA en una ventana deslizante de VENTANA_S segundos."""

    def __init__(self):
        self._lock = threading.Lock()
        self.en_curso = collections.Counter()
        self.historial = collections.defaultdict(collections.deque)

    def entrar(self, ip):
        ahora = time.monotonic()
        with self._lock:
            marcas = self.historial[ip]
            while marcas and ahora - marcas[0] >= VENTANA_S:
                marcas.popleft()
            if self.en_curso[ip] >= LIMITE_CONCURRENTE or len(marcas) >= LIMITE_POR_HORA:
                return False
            self.en_curso[ip] += 1
            marcas.append(ahora)
            return True

    def salir(self, ip):
        with self._lock:
            self.en_curso[ip] -= 1
            if self.en_curso[ip] <= 0:
                del self.en_curso[ip]

    def reiniciar(self):
        with self._lock:
            self.en_curso.clear()
            self.historial.clear()


CACHE_RUTAS = CacheLRU(MAX_CACHE)
LIMITADOR = LimitadorIP()


def _ip_cliente(request):
    reenviada = request.headers.get("x-forwarded-for", "")
    if reenviada.strip():
        return reenviada.split(",")[0].strip()
    return request.client.host if request.client else "desconocida"


@app.post("/api/route", response_model=RouteResponse)
def route(peticion: RouteRequest, request: Request):
    inicio = time.perf_counter()
    if "seleccion" in peticion.model_fields_set:
        raise HTTPException(
            status_code=422, detail="La selección manual fue reemplazada por puntajes."
        )
    try:
        perfil = peticion.perfil or perfiles.PERFIL_DEFECTO
        efectivos = perfiles.combinar(perfil, peticion.puntajes)
        if peticion.fecha not in config.HORARIOS:
            raise planificador.ErrorValidacion(
                f"Fecha sin horario oficial: {peticion.fecha!r}. "
                f"Disponibles: {sorted(config.HORARIOS)}."
            )
        minuto = planificador.hm(peticion.hora_inicio)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    fecha = peticion.fecha
    hora = planificador.a_hora(minuto)
    apertura, cierre = config.HORARIOS[fecha]
    en_horario = planificador.hm(apertura) <= minuto < planificador.hm(cierre)

    # 1) Precálculo del perfil por defecto sin puntajes personalizados. Redondeo hacia
    #    arriba; si llega al cierre no hay clave y se calcula en vivo.
    if en_horario and perfil == perfiles.PERFIL_DEFECTO and not peticion.puntajes:
        paso = PASO_PRECALCULO_MIN
        clave = planificador.a_hora(-(-minuto // paso) * paso)
        guardada = cargar_precalculo(config.DIR_PRECALCULO, fecha).get(clave)
        if guardada is not None:
            return respuesta_precalculada(guardada, hora, clave, inicio)

    # 2) Caché en memoria (la clave usa los puntajes efectivos, no el nombre del perfil).
    clave_cache = (fecha, hora, tuple(sorted(efectivos.items())))
    previa = CACHE_RUTAS.obtener(clave_cache)
    if previa is not None:
        previa["perfil"] = perfil
        previa["calculo_ms"] = round((time.perf_counter() - inicio) * 1000)
        return previa

    # Fuera de horario no hay BD ni solver: no cuenta para el límite.
    if not en_horario:
        return planificador.planificar_op(fecha, hora, efectivos, perfil)

    # 3) Cálculo en vivo con límite por IP.
    ip = _ip_cliente(request)
    if not LIMITADOR.entrar(ip):
        raise HTTPException(
            status_code=429,
            detail=(
                "Demasiadas solicitudes de cálculo desde esta IP "
                f"(máx. {LIMITE_CONCURRENTE} a la vez y {LIMITE_POR_HORA} por hora)."
            ),
        )
    try:
        respuesta = planificador.planificar_op(
            fecha, hora, efectivos, perfil, time_limit=config.OP_TIME_LIMIT_S
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    finally:
        LIMITADOR.salir(ip)
    CACHE_RUTAS.guardar(clave_cache, respuesta)
    return respuesta
