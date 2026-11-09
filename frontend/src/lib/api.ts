/* =====================================================================
   lib/api.ts — RutaApi: ÚNICO punto de acceso a datos.
   Con VITE_USE_MOCKS=true lee los JSON de /assets (con el selector de
   escenario de ?debug=1); si no, llama a la API real a través del proxy
   de Vite: GET /api/park y POST /api/route.
   ===================================================================== */
import type { Park, RouteRequest, RouteResponse } from '../types';
import { buscarFecha, mismoConjunto, validarHora } from './logic';

export const USAR_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true';

const ASSET_BASE = '/assets/';
const MOCK = {
  park: 'park.json',
  ok: 'route_ok.json',
  parcial: 'route_parcial.json',
  hora_invalida: 'route_hora_invalida.json',
} as const;

export type Escenario = 'ok' | 'parcial' | 'hora_invalida';
export const ESCENARIOS: Escenario[] = ['ok', 'parcial', 'hora_invalida'];

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`HTTP ${r.status} ${url}`);
  return (await r.json()) as T;
}

let parkPromise: Promise<Park> | null = null;

/** GET /api/park (o assets/park.json con mocks). Se cachea en el cliente. */
export function getPark(): Promise<Park> {
  if (!parkPromise) {
    const url = USAR_MOCKS ? ASSET_BASE + MOCK.park : '/api/park';
    parkPromise = getJSON<Park>(url).catch((e) => {
      parkPromise = null;
      throw e;
    });
  }
  return parkPromise;
}

/** Reglas del mock (README §4.6):
      1. hora fuera del horario de la fecha                            -> route_hora_invalida
      2. fecha + conjunto de selección = _request de route_parcial     -> route_parcial
      3. cualquier otro caso                                           -> route_ok           */
async function postRouteMock(
  request: RouteRequest,
  escenario?: Escenario,
): Promise<RouteResponse> {
  if (escenario && MOCK[escenario]) return getJSON<RouteResponse>(ASSET_BASE + MOCK[escenario]);
  const park = await getPark();
  const f = buscarFecha(park, request.fecha);
  if (!validarHora(request.hora_inicio, f).ok) {
    return getJSON<RouteResponse>(ASSET_BASE + MOCK.hora_invalida);
  }
  const parcial = await getJSON<RouteResponse>(ASSET_BASE + MOCK.parcial);
  const r = parcial._request;
  if (r && r.fecha === request.fecha && mismoConjunto(r.seleccion, request.seleccion)) {
    return parcial;
  }
  return getJSON<RouteResponse>(ASSET_BASE + MOCK.ok);
}

async function postRouteReal(request: RouteRequest): Promise<RouteResponse> {
  const r = await fetch('/api/route', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  if (!r.ok) {
    let detalle = `HTTP ${r.status}`;
    try {
      const cuerpo = await r.json();
      if (typeof cuerpo?.detail === 'string') detalle = cuerpo.detail;
    } catch {
      /* respuesta sin JSON: se queda el código HTTP */
    }
    throw new Error(detalle);
  }
  return (await r.json()) as RouteResponse;
}

/** POST /api/route. `escenario` solo tiene efecto con mocks (?debug=1). */
export function postRoute(
  request: RouteRequest,
  escenario?: Escenario,
): Promise<RouteResponse> {
  return USAR_MOCKS ? postRouteMock(request, escenario) : postRouteReal(request);
}
