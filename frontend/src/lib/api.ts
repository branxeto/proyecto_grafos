/* =====================================================================
   lib/api.ts — RutaApi: ÚNICO punto de acceso a datos.
   Con VITE_USE_MOCKS=true lee park.json de /assets y los mocks del contrato
   del OP de data/mock/op/ (con el selector de escenario de ?debug=1); si no,
   llama a la API real a través del proxy de Vite:
   GET /api/park, GET /api/perfiles y POST /api/route.
   ===================================================================== */
import type { Park, Perfiles, RouteRequest, RouteResponse } from '../types';
import { buscarFecha, validarHora } from './logic';

export const USAR_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true';

/** Tiempo máximo de espera de POST /api/route (igual que el proxy de Vite). */
export const TIMEOUT_MS = 60_000;

const ASSET_BASE = '/assets/';

/* Mocks del contrato del OP: una sola fuente (data/mock/op, scripts/exportar_mocks.py).
   Carga perezosa: en producción (mocks=false) nunca se piden. */
const MOCKS_OP = import.meta.glob('../../../data/mock/op/*.json', { import: 'default' });

async function mockOp<T>(nombre: string): Promise<T> {
  const cargar = MOCKS_OP[`../../../data/mock/op/${nombre}`];
  if (!cargar) throw new Error(`Mock inexistente: data/mock/op/${nombre}`);
  /* Copia: los componentes no deben poder mutar el módulo compartido. */
  return structuredClone((await cargar()) as T);
}

export type Escenario = 'precalculado' | 'vivo' | 'sin_tiempo' | 'hora_invalida';
export const ESCENARIOS: Escenario[] = ['precalculado', 'vivo', 'sin_tiempo', 'hora_invalida'];
const MOCK_ROUTE: Record<Escenario, string> = {
  precalculado: 'route_ok_precalculado.json',
  vivo: 'route_ok_vivo.json',
  sin_tiempo: 'route_sin_tiempo.json',
  hora_invalida: 'route_hora_invalida.json',
};

/** Error de la API con el código HTTP (0 = red o timeout) y un mensaje para la UI. */
export class ErrorApi extends Error {
  status: number;
  constructor(status: number, mensaje: string) {
    super(mensaje);
    this.name = 'ErrorApi';
    this.status = status;
  }
}

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new ErrorApi(r.status, `HTTP ${r.status} ${url}`);
  return (await r.json()) as T;
}

/** Promesa cacheada en el cliente; si falla se descarta para reintentar. */
function cacheada<T>(cargar: () => Promise<T>): () => Promise<T> {
  let promesa: Promise<T> | null = null;
  return () => {
    if (!promesa) {
      promesa = cargar().catch((e) => {
        promesa = null;
        throw e;
      });
    }
    return promesa;
  };
}

/** GET /api/park (o assets/park.json con mocks). */
export const getPark = cacheada<Park>(() =>
  getJSON<Park>(USAR_MOCKS ? `${ASSET_BASE}park.json` : '/api/park'),
);

/** GET /api/perfiles (o data/mock/op/perfiles.json con mocks). */
export const getPerfiles = cacheada<Perfiles>(() =>
  USAR_MOCKS ? mockOp<Perfiles>('perfiles.json') : getJSON<Perfiles>('/api/perfiles'),
);

/** Reglas del mock:
      1. hora fuera del horario de la fecha                         -> route_hora_invalida
      2. perfil "por_defecto" (o ausente) sin puntajes              -> route_ok_precalculado
      3. fecha + hora + perfil = _request de route_sin_tiempo       -> route_sin_tiempo
      4. cualquier otro caso                                        -> route_ok_vivo        */
async function postRouteMock(req: RouteRequest, escenario?: Escenario): Promise<RouteResponse> {
  if (escenario) return mockOp<RouteResponse>(MOCK_ROUTE[escenario]);
  const park = await getPark();
  if (!validarHora(req.hora_inicio, buscarFecha(park, req.fecha)).ok) {
    return mockOp<RouteResponse>(MOCK_ROUTE.hora_invalida);
  }
  if ((!req.perfil || req.perfil === 'por_defecto') && !req.puntajes) {
    return mockOp<RouteResponse>(MOCK_ROUTE.precalculado);
  }
  const sinTiempo = await mockOp<RouteResponse>(MOCK_ROUTE.sin_tiempo);
  const r = sinTiempo._request;
  if (r && r.fecha === req.fecha && r.hora_inicio === req.hora_inicio && r.perfil === req.perfil) {
    return sinTiempo;
  }
  return mockOp<RouteResponse>(MOCK_ROUTE.vivo);
}

async function postRouteReal(req: RouteRequest): Promise<RouteResponse> {
  const control = new AbortController();
  const temporizador = window.setTimeout(() => control.abort(), TIMEOUT_MS);
  let r: Response;
  try {
    r = await fetch('/api/route', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req),
      signal: control.signal,
    });
  } catch (e) {
    window.clearTimeout(temporizador);
    if ((e as Error)?.name === 'AbortError') {
      throw new ErrorApi(0, 'El cálculo tardó más de 60 s. Intenta de nuevo en unos minutos.');
    }
    throw new ErrorApi(0, 'No se pudo conectar con el servidor. Intenta de nuevo.');
  }
  window.clearTimeout(temporizador);

  if (r.status === 429) {
    throw new ErrorApi(429, 'Demasiadas solicitudes, intenta en unos minutos.');
  }
  if (!r.ok) {
    let detalle = `No se pudo calcular la ruta (HTTP ${r.status}).`;
    try {
      const cuerpo = await r.json();
      /* 422 de la API: detail es texto; los 422 de pydantic traen una lista. */
      if (typeof cuerpo?.detail === 'string') detalle = cuerpo.detail;
      else if (Array.isArray(cuerpo?.detail) && typeof cuerpo.detail[0]?.msg === 'string') {
        detalle = cuerpo.detail[0].msg;
      }
    } catch {
      /* respuesta sin JSON: se queda el código HTTP */
    }
    throw new ErrorApi(r.status, detalle);
  }
  return (await r.json()) as RouteResponse;
}

/** POST /api/route. `escenario` solo tiene efecto con mocks (?debug=1). */
export function postRoute(req: RouteRequest, escenario?: Escenario): Promise<RouteResponse> {
  return USAR_MOCKS ? postRouteMock(req, escenario) : postRouteReal(req);
}
