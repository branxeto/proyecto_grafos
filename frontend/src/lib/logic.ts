/* =====================================================================
   lib/logic.ts — RutaLogic (port de design/claude-design-export/lib/logic.js)
   Lógica pura (sin DOM ni red): validación de hora, tiempo disponible,
   orden de selección, esEstacion, formato y geometría de la ruta.

   Cambios respecto al prototipo, por el contrato corregido de la API:
     · horaSalida  = llegada del 1.er paso − caminata  (antes restaba también la espera,
                     porque `llegada` era en realidad el inicio del juego).
     · terminoEstimado = `salida` del último paso (antes llegada + duración).
     · esEstacion  = nodo.tipo === 'estacion' (antes heurística por nombre).
   ===================================================================== */
import type {
  Arista,
  Descartada,
  FechaHorario,
  ItinerarioItem,
  Nodo,
  Park,
  RouteRequest,
  RouteResponse,
  Zona,
} from '../types';

export interface ValidacionHora {
  ok: boolean;
  mensaje: string;
  disponibleMin: number | null;
}

export interface GeometriaTramo {
  k: number;
  desde: string;
  hacia: string;
  minutos: number;
  nombreDesde: string;
  nombreHacia: string;
  ax: number;
  ay: number;
  bx: number;
  by: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  len: number;
  ang: number;
  esc: number;
  chev: number;
  mx: number;
  my: number;
  delay: number;
  chevDelay: number;
  llegaDelay: number;
}

export const ZONAS: Zona[] = [
  'Main Street U.S.A.',
  'Frontierland',
  'Adventureland',
  'Fantasyland',
  'Discoveryland',
];

/** Duración fija por atracción en el modelo (route_*.json: duracion_min = 3). */
export const DURACION_MIN = 3;
/** Encuadre del mapa: x,y de park.json están normalizadas a este viewBox. */
export const MAPA_W = 737;
export const MAPA_H = 757;
/** Tiempos de animación de la ruta (segundos). */
export const ANIM = { inicio: 0.15, tramo: 0.9, pulsoPorTramo: 1.1, minCalculo: 1.2 };

const DIAS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];
const DIAS_LARGO = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const MESES_LARGO = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
  'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
];

/* ---------- Horas y duraciones ---------- */
/** "09:30" -> 570 (min desde 00:00); null si no es una hora válida. */
export function toMin(hhmm: string | null | undefined): number | null {
  const m = /^(\d{1,2}):(\d{2})/.exec(hhmm || '');
  if (!m) return null;
  const h = +m[1];
  const mi = +m[2];
  if (h > 23 || mi > 59) return null;
  return h * 60 + mi;
}

/** 826 -> "13:46" */
export function fmtHora(min: number): string {
  const t = ((min % 1440) + 1440) % 1440;
  const h = Math.floor(t / 60);
  const m = t % 60;
  return (h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m;
}

/** 750 -> "12 h 30 min" · 120 -> "2 h" · 45 -> "45 min" */
export function fmtDuracion(min: number): string {
  const h = Math.floor(min / 60);
  const m = min % 60;
  if (h && m) return `${h} h ${m} min`;
  if (h) return `${h} h`;
  return `${m} min`;
}

export function plural(n: number, uno: string, varios: string): string {
  return `${n} ${n === 1 ? uno : varios}`;
}

/* ---------- Fechas ---------- */
export function partesFecha(iso: string) {
  const p = iso.split('-');
  const d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
  return { dow: d.getUTCDay(), dia: +p[2], mes: +p[1] - 1 };
}

/** "2026-11-01" -> "Dom 1 nov" */
export function fechaCorta(iso: string): string {
  const x = partesFecha(iso);
  return `${DIAS[x.dow]} ${x.dia} ${MESES[x.mes]}`;
}

/** "2026-11-01" -> "domingo 1 de noviembre" */
export function fechaLarga(iso: string): string {
  const x = partesFecha(iso);
  return `${DIAS_LARGO[x.dow]} ${x.dia} de ${MESES_LARGO[x.mes]}`;
}

export function horario(f: FechaHorario): string {
  return `${f.apertura}–${f.cierre}`;
}

export function buscarFecha(park: Park | null, iso: string): FechaHorario | null {
  return park ? park.fechas.find((f) => f.fecha === iso) || null : null;
}

/* ---------- Validación de hora y tiempo disponible ---------- */
/** hora ∈ [apertura, cierre). */
export function validarHora(hora: string, f: FechaHorario | null): ValidacionHora {
  if (!f) return { ok: false, mensaje: '', disponibleMin: null };
  const t = toMin(hora);
  if (t === null) return { ok: false, mensaje: 'Ingresa una hora de inicio.', disponibleMin: null };
  const a = toMin(f.apertura)!;
  const c = toMin(f.cierre)!;
  if (t < a || t >= c) {
    return {
      ok: false,
      mensaje: `La hora de inicio no es compatible con el horario del parque (${horario(f)}).`,
      disponibleMin: null,
    };
  }
  return { ok: true, mensaje: '', disponibleMin: c - t };
}

/* ---------- Nodos ---------- */
/** Espera del día en minutos, o null si no hay registro. */
export function espera(nodo: Nodo, fecha: string): number | null {
  if (nodo.sin_dato_espera) return null;
  const e = nodo.esperas || {};
  return Object.prototype.hasOwnProperty.call(e, fecha) ? e[fecha] : null;
}

/** ÚNICO punto que decide si un nodo es estación de tren: campo `tipo` de la API. */
export function esEstacion(nodo: Nodo): boolean {
  return nodo.tipo === 'estacion';
}

export function entrada(park: Park | null): Nodo | null {
  return park ? park.nodos.find((n) => n.es_entrada) || null : null;
}

export function indice(park: Park | null): Record<string, Nodo> {
  const m: Record<string, Nodo> = {};
  if (park) park.nodos.forEach((n) => { m[n.id] = n; });
  return m;
}

/** Agrupa los nodos seleccionables (sin la entrada) por zona, en el orden de ZONAS. */
export function agrupar(park: Park): { nombre: Zona; nodos: Nodo[] }[] {
  return ZONAS.map((z) => ({
    nombre: z,
    nodos: park.nodos
      .filter((n) => n.zona === z && !n.es_entrada)
      .sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')),
  }));
}

/* ---------- Orden de selección ---------- */
/** Marca al final o desmarca (el orden es el índice + 1). */
export function toggleSeleccion(sel: string[], id: string): string[] {
  return sel.indexOf(id) >= 0 ? sel.filter((x) => x !== id) : sel.concat([id]);
}

export function quitar(sel: string[], id: string): string[] {
  return sel.filter((x) => x !== id);
}

export function mismoConjunto(a?: string[] | null, b?: string[] | null): boolean {
  if (!a || !b || a.length !== b.length) return false;
  const s = new Set(a);
  return b.every((x) => s.has(x));
}

export function mismaSeleccion(a?: string[] | null, b?: string[] | null): boolean {
  return !!a && !!b && a.length === b.length && a.every((x, i) => x === b[i]);
}

export function construirSolicitud(fecha: string, hora: string, seleccion: string[]): RouteRequest {
  return { fecha, hora_inicio: hora, seleccion: seleccion.slice() };
}

/* ---------- Resultado ---------- */
/** Hora de salida desde la entrada: llegada del 1.er tramo − caminata. */
export function horaSalida(
  resultado: RouteResponse | null,
  solicitud: RouteRequest | null,
): string {
  const it = resultado?.itinerario;
  if (it && it.length) {
    const p = it[0];
    return fmtHora(toMin(p.llegada)! - p.caminata_min);
  }
  return solicitud ? solicitud.hora_inicio : '';
}

/** Término estimado = hora de salida de la última parada. */
export function terminoEstimado(resultado: RouteResponse | null): string | null {
  const it = resultado?.itinerario;
  if (!it || !it.length) return null;
  return it[it.length - 1].salida;
}

/** "8 atracciones · 226 de 720 min · término estimado 13:46" */
export function resumen(resultado: RouteResponse): string {
  const n = resultado.itinerario.length;
  const t = terminoEstimado(resultado);
  return (
    plural(n, 'atracción', 'atracciones') +
    ' · ' + resultado.tiempo_total_min + ' de ' + resultado.t_max_min + ' min' +
    (t ? ` · término estimado ${t}` : '')
  );
}

/** "6 atracciones superan el tiempo máximo: A, B, C. Quita otras o cambia la hora de inicio." */
export function avisoDescartadas(descartadas: Descartada[]): string {
  const n = descartadas.length;
  if (!n) return '';
  const nombres = descartadas.map((d) => d.nombre).join(', ');
  return (
    (n === 1 ? '1 atracción supera' : `${n} atracciones superan`) +
    ' el tiempo máximo: ' + nombres + '. Quita otras o cambia la hora de inicio.'
  );
}

/** id -> item del itinerario. */
export function paradas(resultado: RouteResponse | null): Record<string, ItinerarioItem> {
  const m: Record<string, ItinerarioItem> = {};
  (resultado?.itinerario || []).forEach((it) => { m[it.id] = it; });
  return m;
}

export function descartadasIds(resultado: RouteResponse | null): Record<string, boolean> {
  const m: Record<string, boolean> = {};
  (resultado?.descartadas || []).forEach((d) => { m[d.id] = true; });
  return m;
}

/* ---------- Geometría del mapa ---------- */
export function pct(v: number): string {
  return (v * 100).toFixed(3) + '%';
}

/** Distancia al vecino más cercano, como fracción del ANCHO del mapa (para que las áreas
    de clic, de diámetro ≤ esa distancia, nunca se superpongan). */
export function distanciasMinimas(nodos: Nodo[]): Record<string, number> {
  const k = MAPA_H / MAPA_W;
  const out: Record<string, number> = {};
  nodos.forEach((a) => {
    let best = Infinity;
    nodos.forEach((b) => {
      if (a === b) return;
      const d = Math.hypot(a.x - b.x, (a.y - b.y) * k);
      if (d < best) best = d;
    });
    out[a.id] = best;
  });
  return out;
}

/** Ubicación de la tarjeta flotante según la posición relativa (0..1). */
export function tipCls(x: number, y: number): string {
  let c = 'ro-tip';
  if (y < 0.22) c += ' ro-tip--below';
  if (x < 0.2) c += ' ro-tip--l';
  else if (x > 0.8) c += ' ro-tip--r';
  return c;
}

/** Flechas rectas entre nodos consecutivos según `tramos`. Coordenadas en el viewBox
    737×757; la flecha empieza fuera del nodo origen y termina (con el chevrón) separada
    del nodo destino. */
export function geometriaTramos(
  park: Park | null,
  resultado: RouteResponse | null,
): GeometriaTramo[] {
  const idx = indice(park);
  const W = MAPA_W;
  const H = MAPA_H;
  const A = ANIM;
  const R_INI = 13;
  const R_FIN = 17;
  const CHEV = 8.5;
  return (resultado?.tramos || [])
    .map((t, k): GeometriaTramo | null => {
      const p = idx[t.desde];
      const q = idx[t.hacia];
      if (!p || !q) return null;
      const ax = p.x * W;
      const ay = p.y * H;
      const bx = q.x * W;
      const by = q.y * H;
      const dx = bx - ax;
      const dy = by - ay;
      const L = Math.hypot(dx, dy) || 1;
      const ux = dx / L;
      const uy = dy / L;
      let ri = R_INI;
      let rf = R_FIN;
      let esc = 1;
      if (L < R_INI + R_FIN + 10) {
        ri = L * 0.3;
        rf = L * 0.3;
        esc = Math.max(0.5, L / (R_INI + R_FIN + 10));
      }
      const x1 = ax + ux * ri;
      const y1 = ay + uy * ri;
      const x2 = bx - ux * rf;
      const y2 = by - uy * rf;
      const len = Math.hypot(x2 - x1, y2 - y1);
      const delay = A.inicio + k * A.tramo;
      return {
        k: k + 1,
        desde: t.desde,
        hacia: t.hacia,
        minutos: t.minutos,
        nombreDesde: p.nombre,
        nombreHacia: q.nombre,
        ax, ay, bx, by,
        x1: +x1.toFixed(2), y1: +y1.toFixed(2), x2: +x2.toFixed(2), y2: +y2.toFixed(2),
        len: +len.toFixed(2),
        ang: +((Math.atan2(dy, dx) * 180) / Math.PI).toFixed(2),
        esc: +esc.toFixed(3),
        chev: +(CHEV * esc).toFixed(2),
        mx: (p.x + q.x) / 2,
        my: (p.y + q.y) / 2,
        delay: +delay.toFixed(2),
        chevDelay: +(delay + A.tramo * 0.85).toFixed(2),
        llegaDelay: +(delay + A.tramo).toFixed(2),
      };
    })
    .filter((g): g is GeometriaTramo => g !== null);
}

/** Posición de una arista en el viewBox, para la capa de la red. */
export function geometriaArista(idx: Record<string, Nodo>, a: Arista) {
  const p = idx[a.a];
  const q = idx[a.b];
  return {
    x1: (p.x * MAPA_W).toFixed(2),
    y1: (p.y * MAPA_H).toFixed(2),
    x2: (q.x * MAPA_W).toFixed(2),
    y2: (q.y * MAPA_H).toFixed(2),
  };
}

/* ---------- Entorno ---------- */
/** Modo debug: SOLO con ?debug=1 en la URL. */
export function debugActivo(loc?: { search?: string }): boolean {
  try {
    return /[?&]debug=1(&|$)/.test((loc || window.location).search || '');
  } catch {
    return false;
  }
}

export function prefiereMenosMovimiento(): boolean {
  try {
    return !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  } catch {
    return false;
  }
}

export function esMovil(): boolean {
  try {
    return !!window.matchMedia?.('(max-width: 820px)').matches;
  } catch {
    return false;
  }
}

/** Conexión con ahorro de datos activado (Hero: solo póster). */
export function ahorroDatos(): boolean {
  try {
    const nav = navigator as Navigator & { connection?: { saveData?: boolean } };
    return !!nav.connection?.saveData;
  } catch {
    return false;
  }
}

/** Texto secundario del estado Calculando cuando la espera supera 4 s. */
export function textoCalculoLento(n: number): string {
  return `Optimizando ${n} atracciones, puede tardar unos segundos…`;
}
