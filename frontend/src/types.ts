/* =====================================================================
   Contrato de datos de la API (design/claude-design-export/README.md §3)
   más los campos añadidos por el backend: `tipo` en los nodos y
   `inicio_juego`, `salida`, `sin_dato_espera`, `resoluciones_milp`,
   `gap_min` y el estado 'sin_tiempo' en la ruta.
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

export interface RouteRequest {
  fecha: string;
  hora_inicio: string;
  seleccion: string[]; // ids en ORDEN de selección = prioridad de descarte
}

export type EstadoRuta = 'ok' | 'parcial' | 'sin_tiempo' | 'hora_invalida';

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
}

export interface Tramo {
  desde: string;
  hacia: string;
  minutos: number;
}

export interface Descartada {
  id: string;
  nombre: string;
}

export interface RouteResponse {
  estado: EstadoRuta;
  mensaje: string;
  t_max_min: number | null;
  tiempo_total_min: number;
  calculo_ms: number;
  resoluciones_milp: number;
  gap_min: number;
  itinerario: ItinerarioItem[];
  tramos: Tramo[];
  descartadas: Descartada[];
  _request?: RouteRequest; // solo en los JSON de ejemplo
}

export type Modo = 'seleccion' | 'calculando' | 'resultado';

export interface Acciones {
  fecha: (iso: string) => void;
  hora: (hhmm: string) => void;
  toggle: (id: string) => void;
  quitar: (id: string) => void;
  calcular: () => void;
  editar: () => void;
  hover: (id: string | null) => void;
}
