/* =====================================================================
   Contrato de datos de la API. GET /api/park: design/claude-design-export/README.md §3
   más `tipo` en los nodos. GET /api/perfiles y POST /api/route: contrato del OP con
   puntajes de la Fase 3a (api/app.py: Perfiles, RouteRequest, RouteResponse).
   ===================================================================== */

export type Zona =
  | 'Main Street U.S.A.'
  | 'Frontierland'
  | 'Adventureland'
  | 'Fantasyland'
  | 'Discoveryland';

export type TipoNodo = 'entrada' | 'estacion' | 'atraccion';

export interface FechaHorario {
  fecha: string; // YYYY-MM-DD
  apertura: string; // HH:mm
  cierre: string; // HH:mm
}

export interface Nodo {
  id: string;
  nombre: string;
  zona: Zona;
  lat: number;
  lon: number;
  x: number; // 0–1, encuadre 737×757
  y: number;
  es_entrada: boolean;
  sin_dato_espera: boolean;
  esperas: Record<string, number>; // fecha -> minutos
  tipo?: TipoNodo;
}

export interface Arista {
  a: string;
  b: string;
  minutos: number;
}

export interface Park {
  parque: { nombre: string; ubicacion: string; entrada_id: string };
  fechas: FechaHorario[];
  nodos: Nodo[];
  aristas: Arista[];
}

/* ---------- GET /api/perfiles ---------- */
export type Categoria = 'infantil' | 'familiar' | 'adrenalina';

export interface PerfilInfo {
  id: string;
  nombre: string;
}

export interface Perfiles {
  perfiles: PerfilInfo[]; // orden de presentación; el primero es "por_defecto"
  categorias: Record<string, Categoria>; // id -> categoría (las 32 candidatas posibles)
  puntajes: Record<string, Record<string, number>>; // perfil -> id -> 0–10
}

/** id -> puntaje 0–10 */
export type Puntajes = Record<string, number>;

/* ---------- POST /api/route ---------- */
export interface RouteRequest {
  fecha: string; // YYYY-MM-DD
  hora_inicio: string; // HH:mm
  perfil?: string;
  /** Solo si el usuario modificó algún valor: sobrescribe los puntajes del perfil. */
  puntajes?: Puntajes;
}

export type EstadoRuta = 'ok' | 'hora_invalida' | 'sin_tiempo' | 'sin_candidatas';
export type Metodo = 'precalculado' | 'milp' | 'milp_limite' | 'voraz';
export type MotivoExclusion = 'estacion' | 'sin_dato_espera' | 'puntaje_cero';

export interface ItinerarioItem {
  orden: number;
  id: string;
  nombre: string;
  desde_id: string;
  llegada: string; // HH:mm — llegada física (antes de la fila)
  inicio_juego: string; // HH:mm — subida a la atracción
  salida: string; // HH:mm — fin de la atracción
  caminata_min: number;
  espera_min: number;
  duracion_min: number;
  acumulado_min: number;
  sin_dato_espera: boolean;
  puntaje: number;
}

export interface Tramo {
  desde: string;
  hacia: string;
  minutos: number;
}

export interface NoIncluida {
  id: string;
  nombre: string;
  puntaje: number;
}

export interface Excluida {
  id: string;
  nombre: string;
  motivo: MotivoExclusion;
}

export interface RouteResponse {
  estado: EstadoRuta;
  mensaje: string;
  fecha: string;
  hora_inicio: string; // la usada en el cálculo (puede venir redondeada)
  perfil: string;
  t_max_min: number | null; // null en hora_invalida
  tiempo_total_min: number;
  puntaje_total: number;
  n_candidatas: number; // candidatas con puntaje > 0
  n_visitadas: number;
  calculo_ms: number;
  metodo: Metodo | null; // null si no hubo ruta
  optimo_verificado: boolean | null;
  brecha_puntos: number | null; // solo si no es óptimo verificado
  itinerario: ItinerarioItem[];
  tramos: Tramo[]; // entrada → 1 → 2 → …
  no_incluidas: NoIncluida[];
  excluidas: Excluida[];
  _request?: RouteRequest; // solo en los JSON de ejemplo (data/mock/op)
}

export type Modo = 'seleccion' | 'calculando' | 'resultado';

export interface Acciones {
  fecha: (iso: string) => void;
  hora: (hhmm: string) => void;
  perfil: (id: string) => void;
  puntaje: (id: string, valor: number) => void;
  restablecer: () => void;
  /** Clic en un nodo del mapa: abre su zona en la lista y enfoca su control. */
  foco: (id: string) => void;
  calcular: () => void;
  editar: () => void;
  hover: (id: string | null) => void;
}
