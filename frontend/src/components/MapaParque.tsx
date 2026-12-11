/* Panel 2.2: ilustración · red de aristas · RutaOverlay · nodos · tarjeta flotante,
   más los estados Calculando y Resultado. Presentacional.
   En la etapa de selección la intensidad terracota de cada nodo refleja su puntaje 0–10;
   en el resultado, la ruta va en turquesa y las no incluidas con contorno discontinuo. */
import { useMemo, useState } from 'react';

import * as L from '../lib/logic';
import type { Acciones, Modo, Park, Puntajes, RouteResponse } from '../types';
import type { Progreso } from './Planificador';
import RutaOverlay from './RutaOverlay';

interface Props {
  park: Park;
  fecha: string;
  puntajes: Puntajes;
  candidatas: Set<string>;
  modo: Modo;
  resultado: RouteResponse | null;
  hoverId: string | null;
  /** Segundos del cálculo en curso y n.º de atracciones si ya supera 3 s; null si no calcula. */
  progreso: Progreso | null;
  debug: boolean;
  acciones: Acciones;
}

type Hover = { t: 'n' | 'e' | 'tramo'; id: string | number } | null;

interface Fila {
  k: string;
  v: string;
}

export default function MapaParque({
  park,
  fecha,
  puntajes,
  candidatas,
  modo,
  resultado,
  hoverId,
  progreso,
  debug,
  acciones,
}: Props) {
  const [hover, setHover] = useState<Hover>(null);
  const [osmOn, setOsmOn] = useState(false);

  const enRes = modo === 'resultado' && !!resultado;
  const calc = modo === 'calculando';
  const editable = modo === 'seleccion';

  const idx = useMemo(() => L.indice(park), [park]);
  const nnMap = useMemo(
    () => L.distanciasMinimas(park.nodos.filter((n) => !n.es_entrada)),
    [park],
  );

  const paradas = enRes ? L.paradas(resultado) : {};
  const noInc = enRes ? L.noIncluidas(resultado) : {};
  /* Orden estable de las candidatas con interés (retardo del pulso al calcular). */
  const ordenInteres: Record<string, number> = {};
  park.nodos
    .filter((n) => candidatas.has(n.id) && (puntajes[n.id] ?? 0) > 0)
    .forEach((n, k) => { ordenInteres[n.id] = k; });
  const geo = useMemo(
    () => (enRes ? L.geometriaTramos(park, resultado) : []),
    [enRes, park, resultado],
  );
  const llegada: Record<string, number> = {};
  geo.forEach((g) => { llegada[g.hacia] = g.llegaDelay; });
  const ultimoId =
    enRes && resultado!.itinerario.length
      ? resultado!.itinerario[resultado!.itinerario.length - 1].id
      : null;
  const hotNode = hover && hover.t === 'n' ? String(hover.id) : hoverId;

  const limpiarSi = (h: NonNullable<Hover>) => {
    setHover((cur) => (cur && cur.t === h.t && cur.id === h.id ? null : cur));
  };

  /* --- tarjeta flotante --- */
  let tip:
    | { titulo: string; sub: string; filas: Fila[]; x: number; y: number; cls?: string }
    | null = null;
  if (hover && hover.t === 'n' && idx[String(hover.id)]) {
    const hn = idx[String(hover.id)];
    const hp = paradas[hn.id];
    if (hn.es_entrada) {
      tip = {
        titulo: hn.nombre,
        sub: `Punto de partida · ${hn.zona}`,
        filas: enRes ? [{ k: 'Salida', v: L.horaSalida(resultado, null) }] : [],
        x: hn.x,
        y: hn.y,
      };
    } else if (enRes && hp) {
      tip = {
        titulo: hn.nombre,
        sub: `Parada ${hp.orden} · ${hn.zona}`,
        cls: 'is-ruta',
        x: hn.x,
        y: hn.y,
        filas: [
          { k: 'Llegada', v: hp.llegada },
          { k: 'Subida', v: hp.inicio_juego },
          { k: 'Caminata', v: `${hp.caminata_min} min` },
          {
            k: 'Espera',
            v: hp.sin_dato_espera ? 'Sin registro de espera' : `${hp.espera_min} min`,
          },
          { k: 'Duración', v: `${hp.duracion_min} min` },
          { k: 'Acumulado', v: `${hp.acumulado_min} min` },
        ],
      };
    } else if (enRes && noInc[hn.id] !== undefined) {
      tip = {
        titulo: hn.nombre,
        sub: hn.zona,
        cls: 'is-desc',
        x: hn.x,
        y: hn.y,
        filas: [
          { k: 'Estado', v: 'No incluida en la ruta óptima' },
          { k: 'Puntaje', v: String(noInc[hn.id]) },
        ],
      };
    } else {
      const he = L.espera(hn, fecha);
      const filas: Fila[] = [
        { k: 'Espera del día', v: he === null ? 'Sin registro de espera' : `${he} min` },
        { k: 'Duración', v: `${L.DURACION_MIN} min` },
      ];
      if (candidatas.has(hn.id)) {
        const p = puntajes[hn.id] ?? 0;
        filas.push({ k: 'Puntaje', v: p === 0 ? '0 · No me interesa' : `${p} de 10` });
      } else {
        filas.push({ k: 'Ruta', v: L.textoMotivo(L.motivoExclusion(hn)) });
      }
      tip = {
        titulo: hn.nombre,
        sub: hn.zona + (L.esEstacion(hn) ? ' · Estación de tren' : ''),
        filas,
        x: hn.x,
        y: hn.y,
      };
    }
  } else if (hover && hover.t === 'e' && park.aristas[Number(hover.id)] && !enRes) {
    const ar = park.aristas[Number(hover.id)];
    const pa = idx[ar.a];
    const pb = idx[ar.b];
    tip = {
      titulo: `Caminata: ${ar.minutos} min`,
      sub: `${pa.nombre} ↔ ${pb.nombre}`,
      filas: [],
      x: (pa.x + pb.x) / 2,
      y: (pa.y + pb.y) / 2,
    };
  } else if (hover && hover.t === 'tramo' && geo[Number(hover.id) - 1]) {
    const g = geo[Number(hover.id) - 1];
    tip = {
      titulo: `Tramo ${g.k} · caminata ${g.minutos} min`,
      sub: `${g.nombreDesde} → ${g.nombreHacia}`,
      cls: 'is-ruta',
      filas: [],
      x: g.mx,
      y: g.my,
    };
  }

  const ent = L.entrada(park);
  const aristas = park.aristas.map((a, i) => {
    const g = L.geometriaArista(idx, a);
    const hot =
      !enRes &&
      !calc &&
      ((hover && hover.t === 'e' && hover.id === i) ||
        (!!hotNode && (a.a === hotNode || a.b === hotNode)));
    return { ...g, i, cls: hot ? 'ro-edge is-hot' : 'ro-edge' };
  });

  return (
    <section
      id="ro-mapa"
      className="ro-panel ro-map-panel"
      aria-labelledby="ro-map-title"
      style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)', scrollMarginTop: 12 }}
    >
      <div className="ro-panel-head">
        <h3 id="ro-map-title" className="ro-panel-title">
          Mapa del parque
        </h3>
        <div className="ro-map-tools">
          <div className="ro-legend" aria-hidden="true">
            {!enRes ? (
              <>
                <span className="ro-legend-i">
                  <span className="ro-lg" />
                  Atracción
                </span>
                <span className="ro-legend-i">
                  <span className="ro-lg ro-lg--est" />
                  Estación
                </span>
                <span className="ro-legend-i">
                  <span className="ro-lg ro-lg--ent" />
                  Entrada
                </span>
                <span className="ro-legend-i">
                  <span className="ro-lg ro-lg--p" />
                  Intensidad = puntaje
                </span>
              </>
            ) : (
              <>
                <span className="ro-legend-i">
                  <span className="ro-lg ro-lg--ent" />
                  Entrada
                </span>
                <span className="ro-legend-i">
                  <span className="ro-lg ro-lg--ruta" />
                  Ruta
                </span>
                <span className="ro-legend-i">
                  <span className="ro-lg ro-lg--desc" />
                  No incluida
                </span>
              </>
            )}
          </div>
          {debug && (
            <button
              type="button"
              className="ro-dbg"
              aria-pressed={osmOn}
              onClick={() => setOsmOn((o) => !o)}
            >
              Superponer OSM 40%
            </button>
          )}
        </div>
      </div>
      <div className="ro-stage">
        <div
          className={`ro-mapbox${calc ? ' is-calc' : ''}${enRes ? ' is-res' : ''}`}
          onMouseLeave={() => setHover(null)}
        >
          {/* Capa 1: ilustración (viewBox 0 0 737 757) */}
          <img
            className="ro-map-layer ro-map-ill"
            src="/assets/mapa-parque.svg"
            alt=""
            aria-hidden="true"
            width={737}
            height={757}
          />
          {debug && osmOn && (
            <img
              className="ro-map-layer ro-map-osm"
              src="/assets/osm_base_alineada.png"
              alt=""
              aria-hidden="true"
              width={737}
              height={757}
            />
          )}
          <div aria-hidden="true">
            <span className="ro-zl" style={{ left: '54%', top: '29.5%' }}>
              Fantasyland
            </span>
            <span className="ro-zl" style={{ left: '86%', top: '44%' }}>
              Discoveryland
            </span>
            <span className="ro-zl" style={{ left: '22%', top: '63.5%' }}>
              Adventureland
            </span>
            <span className="ro-zl" style={{ left: '25%', top: '74.5%' }}>
              Frontierland
            </span>
            <span
              className="ro-zl"
              style={{ left: '72.5%', top: '55%', transform: 'translate(-50%, -50%) rotate(46deg)' }}
            >
              Main Street U.S.A.
            </span>
          </div>

          {/* Capa 2: red de aristas (39) */}
          <svg className="ro-map-svg" viewBox="0 0 737 757" aria-hidden="true">
            {aristas.map((e) => (
              <line key={`e${e.i}`} className={e.cls} x1={e.x1} y1={e.y1} x2={e.x2} y2={e.y2} />
            ))}
            {editable &&
              aristas.map((e) => (
                <line
                  key={`h${e.i}`}
                  className="ro-edge-hit"
                  x1={e.x1}
                  y1={e.y1}
                  x2={e.x2}
                  y2={e.y2}
                  onMouseEnter={() => setHover({ t: 'e', id: e.i })}
                  onMouseLeave={() => limpiarSi({ t: 'e', id: e.i })}
                />
              ))}
          </svg>

          {/* Capa 3: ruta (flechas) — solo en estado Resultado */}
          {enRes && (
            <RutaOverlay
              park={park}
              resultado={resultado}
              tramoActivo={hover && hover.t === 'tramo' ? Number(hover.id) : 0}
              alHoverTramo={(k) =>
                k ? setHover({ t: 'tramo', id: k }) : setHover((cur) => (cur?.t === 'tramo' ? null : cur))
              }
            />
          )}

          {/* Capa 4: nodos (37) */}
          {ent && (
            <div
              className={`ro-node-ent${enRes ? ' is-ruta' : ''}`}
              style={{ left: L.pct(ent.x), top: L.pct(ent.y) }}
              onMouseEnter={() => setHover({ t: 'n', id: ent.id })}
              onMouseLeave={() => limpiarSi({ t: 'n', id: ent.id })}
            />
          )}
          {park.nodos
            .filter((nd) => !nd.es_entrada)
            .map((nd) => {
              const esCand = candidatas.has(nd.id);
              const punt = esCand ? (puntajes[nd.id] ?? 0) : 0;
              const on = esCand && punt > 0;
              const est = L.esEstacion(nd);
              const p = paradas[nd.id];
              const esRuta = !!p;
              const esNoInc = enRes && noInc[nd.id] !== undefined;
              const esp = L.espera(nd, fecha);
              let cls = 'ro-node' + (est ? ' is-est' : '');
              let num = '';
              let aria: string;
              if (enRes) {
                if (esRuta) {
                  cls += ' is-ruta' + (nd.id === ultimoId ? ' is-ultimo' : '');
                  num = String(p.orden);
                } else if (esNoInc) cls += ' is-desc';
                else cls += ' is-dim';
                aria = esRuta
                  ? `Parada ${p.orden}: ${nd.nombre}, llegada ${p.llegada}, puntaje ${p.puntaje}`
                  : nd.nombre +
                    (esNoInc
                      ? `, no incluida en la ruta óptima, puntaje ${noInc[nd.id]}`
                      : ', fuera de la ruta');
              } else {
                if (on) cls += ' is-on is-score';
                else if (esCand) cls += ' is-cero';
                else cls += ' is-excl';
                aria =
                  `${nd.nombre}, ${nd.zona}` +
                  (est ? ', estación de tren' : '') +
                  ', ' +
                  (esCand
                    ? `espera ${esp} min, puntaje ${punt}${punt === 0 ? ', no me interesa' : ''}`
                    : `no disponible: ${L.textoMotivo(L.motivoExclusion(nd)).toLowerCase()}`);
              }
              if (hotNode === nd.id) cls += ' is-hot';
              return (
                <button
                  key={nd.id}
                  type="button"
                  className={cls}
                  style={
                    {
                      left: L.pct(nd.x),
                      top: L.pct(nd.y),
                      '--nn': (nnMap[nd.id] || 1).toFixed(4),
                      '--i': ordenInteres[nd.id] ?? 0,
                      '--p': (punt / L.PUNTAJE_MAX).toFixed(2),
                      '--arr': `${llegada[nd.id] || 0}s`,
                    } as React.CSSProperties
                  }
                  aria-disabled={!editable || !esCand}
                  aria-label={aria}
                  onClick={() => {
                    if (editable && esCand) acciones.foco(nd.id);
                  }}
                  onMouseEnter={() => setHover({ t: 'n', id: nd.id })}
                  onMouseLeave={() => limpiarSi({ t: 'n', id: nd.id })}
                  onFocus={() => setHover({ t: 'n', id: nd.id })}
                  onBlur={() => limpiarSi({ t: 'n', id: nd.id })}
                >
                  <span className="ro-node-dot">{num}</span>
                </button>
              );
            })}

          {/* Estado Calculando */}
          {calc && (
            <>
              <div className="ro-sweep" aria-hidden="true" />
              <div className="ro-calc-pill" aria-hidden="true">
                <span className="ro-calc-dot" />
                <span className="ro-calc-txt">
                  <span>
                    Calculando ruta óptima…{' '}
                    <span className="ro-calc-seg">{`${progreso?.segundos ?? 0} s`}</span>
                  </span>
                  {progreso?.lento != null && (
                    <span className="ro-calc-sub">{L.textoCalculoLento(progreso.lento)}</span>
                  )}
                </span>
              </div>
            </>
          )}

          {/* Tarjeta flotante */}
          {tip && (
            <div
              className={L.tipCls(tip.x, tip.y) + (tip.cls ? ` ${tip.cls}` : '')}
              style={{ left: L.pct(tip.x), top: L.pct(tip.y) }}
              role="tooltip"
            >
              <p className="ro-tip-t">{tip.titulo}</p>
              <p className="ro-tip-s">{tip.sub}</p>
              {tip.filas.length > 0 && (
                <dl className="ro-tip-rows">
                  {tip.filas.map((f) => (
                    <div key={f.k} style={{ display: 'contents' }}>
                      <dt>{f.k}</dt>
                      <dd>{f.v}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
