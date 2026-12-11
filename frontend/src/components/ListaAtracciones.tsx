/* Panel 2.1: preferencias (fecha · hora · perfil · puntaje 0–10 por atracción, por zona)
   y, en modo resultado, el orden del recorrido.
   Presentacional: todo el estado viene del Planificador. */
import { useEffect, useRef, useState } from 'react';

import * as L from '../lib/logic';
import type {
  Acciones,
  Modo,
  Park,
  Perfiles,
  Puntajes,
  RouteRequest,
  RouteResponse,
} from '../types';

interface Props {
  park: Park;
  perfiles: Perfiles;
  fecha: string;
  hora: string;
  perfil: string;
  ajustes: Puntajes;
  puntajes: Puntajes; // efectivos (perfil + ajustes)
  candidatas: Set<string>;
  nInteres: number;
  modo: Modo;
  resultado: RouteResponse | null;
  solicitud: RouteRequest | null;
  mensajeHora: string;
  errorCalculo: string;
  /** Pedido de foco desde el mapa (n cambia en cada clic). */
  foco: { id: string; n: number } | null;
  acciones: Acciones;
}

const PERSONALIZADO = '__personalizado__';

export default function ListaAtracciones({
  park,
  perfiles,
  fecha,
  hora,
  perfil,
  ajustes,
  puntajes,
  candidatas,
  nInteres,
  modo,
  resultado,
  solicitud,
  mensajeHora,
  errorCalculo,
  foco,
  acciones,
}: Props) {
  const [zonasAbiertas, setZonasAbiertas] = useState<Record<string, boolean>>({});
  const [movil] = useState(() => L.esMovil());
  const body = useRef<HTMLDivElement | null>(null);
  const modoPrev = useRef<Modo | undefined>(undefined);

  const enRes = modo === 'resultado' && !!resultado;
  const calc = modo === 'calculando';
  const personalizado = L.hayAjustes(ajustes);

  /* Al cambiar de modo (selección ↔ resultado) el contenido vuelve al inicio. */
  useEffect(() => {
    if (modoPrev.current !== undefined && modoPrev.current !== modo && modo !== 'calculando') {
      if (body.current) body.current.scrollTop = 0;
    }
    modoPrev.current = modo;
  }, [modo]);

  const idx = L.indice(park);

  /* Clic en un nodo del mapa: abre su zona y enfoca su control. */
  useEffect(() => {
    if (!foco) return;
    const nodo = L.indice(park)[foco.id];
    if (!nodo) return;
    setZonasAbiertas((prev) => ({ ...prev, [nodo.zona]: true }));
    const t = window.setTimeout(() => {
      const el = document.getElementById(`ro-p-${foco.id}`);
      el?.scrollIntoView({ block: 'center', behavior: L.prefiereMenosMovimiento() ? 'auto' : 'smooth' });
      (el as HTMLElement | null)?.focus({ preventScroll: true });
    }, 30);
    return () => window.clearTimeout(t);
  }, [foco, park]);

  const f = L.buscarFecha(park, fecha);
  const v = L.validarHora(hora, f);
  const ent = L.entrada(park);
  const nombrePerfil = (id: string) => perfiles.perfiles.find((p) => p.id === id)?.nombre ?? id;

  const hover = (id: string) => ({
    onMouseEnter: () => acciones.hover(id),
    onMouseLeave: () => acciones.hover(null),
  });

  let hint: string;
  let hintCls = 'ro-foot-hint';
  if (calc) hint = 'Calculando ruta óptima…';
  else if (enRes) hint = 'Edita las preferencias para recalcular';
  else if (!v.ok) hint = 'Revisa la hora de inicio';
  else if (nInteres === 0) {
    hint = 'Todas en 0: sube el puntaje de alguna atracción';
    hintCls += ' is-warn';
  } else hint = 'Mayor puntaje = más prioridad en la ruta';

  return (
    <aside
      className="ro-panel ro-list-panel"
      aria-labelledby="ro-list-title"
      style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)' }}
    >
      <div className="ro-panel-head">
        <h3 id="ro-list-title" className="ro-panel-title">
          {enRes ? 'Tu recorrido' : 'Tus preferencias'}
        </h3>
      </div>

      <div className="ro-panel-body" ref={body}>
        {!enRes && (
          <>
            <div className="ro-block">
              <span className="ro-label" id="ro-fecha-label">
                Fecha de visita
              </span>
              <div className="ro-chips" role="group" aria-labelledby="ro-fecha-label">
                {park.fechas.map((x) => {
                  const on = x.fecha === fecha;
                  return (
                    <button
                      key={x.fecha}
                      type="button"
                      className={on ? 'ro-chip is-on' : 'ro-chip'}
                      aria-pressed={on}
                      aria-label={`${L.fechaLarga(x.fecha)}, horario ${x.apertura} a ${x.cierre}`}
                      disabled={calc}
                      onClick={() => acciones.fecha(x.fecha)}
                    >
                      <span className="ro-chip-dia">{L.fechaCorta(x.fecha)}</span>
                      <span className="ro-chip-hora">{L.horario(x)}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="ro-block">
              <label className="ro-label" htmlFor="ro-hora">
                Hora de inicio del recorrido
              </label>
              <div className="ro-hora-row">
                <input
                  id="ro-hora"
                  type="time"
                  step={L.PASO_MIN * 60}
                  className={v.ok && !mensajeHora ? 'ro-time' : 'ro-time is-bad'}
                  value={hora}
                  disabled={calc}
                  onChange={(e) => acciones.hora(e.target.value)}
                  aria-invalid={!(v.ok && !mensajeHora)}
                  aria-describedby="ro-hora-msg"
                />
                <div className="ro-disp">
                  <span className="ro-disp-k">Tiempo disponible</span>
                  <span className="ro-disp-v">
                    {v.ok ? L.fmtDuracion(v.disponibleMin!) : '—'}
                  </span>
                </div>
              </div>
              <p id="ro-hora-msg" className="ro-error" aria-live="polite">
                {mensajeHora || v.mensaje}
              </p>
            </div>

            <div className="ro-block">
              <div className="ro-partida">
                <span className="ro-entry-icon" aria-hidden="true" />
                <div>
                  <span className="ro-partida-k">Punto de partida</span>
                  <span className="ro-partida-v">
                    <span className="ro-station" aria-hidden="true" />
                    {ent ? ent.nombre : ''}
                  </span>
                </div>
              </div>
            </div>

            <div className="ro-block">
              <label className="ro-label" htmlFor="ro-perfil">
                Perfil de visita
              </label>
              <div className="ro-perfil-row">
                <select
                  id="ro-perfil"
                  className="ro-select"
                  value={personalizado ? PERSONALIZADO : perfil}
                  disabled={calc}
                  onChange={(e) => {
                    if (e.target.value !== PERSONALIZADO) acciones.perfil(e.target.value);
                  }}
                  aria-describedby="ro-perfil-nota"
                >
                  {perfiles.perfiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.nombre}
                    </option>
                  ))}
                  {personalizado && (
                    <option value={PERSONALIZADO} disabled>
                      Personalizado
                    </option>
                  )}
                </select>
                <button
                  type="button"
                  className="ro-btn2"
                  disabled={calc || !personalizado}
                  onClick={acciones.restablecer}
                >
                  Restablecer perfil
                </button>
              </div>
              <p id="ro-perfil-nota" className="ro-perfil-nota">
                {personalizado
                  ? `Basado en «${nombrePerfil(perfil)}» con ${L.plural(
                      Object.keys(ajustes).length,
                      'ajuste',
                      'ajustes',
                    )}.`
                  : 'Cada perfil precarga un puntaje 0–10 por atracción; ajústalos abajo.'}
              </p>
            </div>

            {L.agrupar(park).map((g, gi) => {
              const expanded = Object.prototype.hasOwnProperty.call(zonasAbiertas, g.nombre)
                ? zonasAbiertas[g.nombre]
                : !movil;
              const cand = g.nodos.filter((nd) => candidatas.has(nd.id));
              const excl = g.nodos.filter((nd) => !candidatas.has(nd.id));
              const nz = cand.filter((nd) => (puntajes[nd.id] ?? 0) > 0).length;
              const domId = `ro-zona-${gi}`;
              return (
                <div className="ro-zona" key={g.nombre}>
                  <button
                    type="button"
                    className="ro-zona-head"
                    aria-expanded={expanded}
                    aria-controls={domId}
                    onClick={() =>
                      setZonasAbiertas((prev) => ({ ...prev, [g.nombre]: !expanded }))
                    }
                  >
                    <span className="ro-zona-nombre">{g.nombre}</span>
                    <span
                      className={nz ? 'ro-zona-count has-sel' : 'ro-zona-count'}
                      aria-label={`${nz} de ${cand.length} con interés`}
                    >
                      {`${nz}/${cand.length}`}
                    </span>
                    <svg
                      className={expanded ? 'ro-chev' : 'ro-chev is-closed'}
                      viewBox="0 0 16 16"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.6"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      aria-hidden="true"
                    >
                      <path d="M4 6l4 4 4-4" />
                    </svg>
                  </button>
                  {expanded && (
                    <ul className="ro-rows" id={domId}>
                      {cand.map((nd) => {
                        const p = puntajes[nd.id] ?? 0;
                        const esp = L.espera(nd, fecha);
                        const ajustado = Object.prototype.hasOwnProperty.call(ajustes, nd.id);
                        const h = hover(nd.id);
                        const inputId = `ro-p-${nd.id}`;
                        return (
                          <li
                            key={nd.id}
                            className={`ro-prow${p === 0 ? ' is-cero' : ''}`}
                            style={{ '--p': p / L.PUNTAJE_MAX } as React.CSSProperties}
                            onMouseEnter={h.onMouseEnter}
                            onMouseLeave={h.onMouseLeave}
                          >
                            <label className="ro-prow-name" htmlFor={inputId}>
                              <span>{nd.nombre}</span>
                              <span className="ro-prow-meta">
                                {p === 0 ? (
                                  <span className="ro-nomeint">No me interesa</span>
                                ) : (
                                  `Espera ${esp} min`
                                )}
                                {ajustado && <span className="ro-ajustado"> · ajustado</span>}
                              </span>
                            </label>
                            <input
                              id={inputId}
                              type="range"
                              className="ro-range"
                              min={0}
                              max={L.PUNTAJE_MAX}
                              step={1}
                              value={p}
                              disabled={calc}
                              aria-valuetext={p === 0 ? '0, no me interesa' : `${p} de 10`}
                              onChange={(e) => acciones.puntaje(nd.id, Number(e.target.value))}
                              onFocus={h.onMouseEnter}
                              onBlur={h.onMouseLeave}
                            />
                            <output className="ro-pval" htmlFor={inputId} aria-hidden="true">
                              {p}
                            </output>
                          </li>
                        );
                      })}
                      {excl.map((nd) => {
                        const motivo = L.motivoExclusion(nd);
                        const est = motivo === 'estacion';
                        const h = hover(nd.id);
                        return (
                          <li
                            key={nd.id}
                            className="ro-prow is-excl"
                            aria-disabled="true"
                            onMouseEnter={h.onMouseEnter}
                            onMouseLeave={h.onMouseLeave}
                          >
                            <span className="ro-prow-name">
                              <span>
                                {est && (
                                  <span
                                    className="ro-station"
                                    title="Estación de tren"
                                    aria-hidden="true"
                                  />
                                )}
                                {nd.nombre}
                              </span>
                              <span className="ro-prow-meta">No disponible para la ruta</span>
                            </span>
                            <span className="ro-tag">{L.textoMotivo(motivo)}</span>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </div>
              );
            })}
          </>
        )}

        {enRes && (
          <>
            <div className="ro-ctx">
              <span>
                {solicitud
                  ? `${L.fechaCorta(solicitud.fecha)} · inicio ${resultado!.hora_inicio} · ` +
                    (solicitud.puntajes
                      ? `Personalizado (${nombrePerfil(solicitud.perfil || L.PERFIL_DEFECTO)})`
                      : nombrePerfil(solicitud.perfil || L.PERFIL_DEFECTO))
                  : ''}
              </span>
              <button type="button" className="ro-btn2" onClick={acciones.editar}>
                Editar preferencias
              </button>
            </div>
            <div className="ro-block">
              <div className="ro-partida">
                <span className="ro-entry-icon" aria-hidden="true" />
                <div>
                  <span className="ro-partida-k">Salida</span>
                  <span className="ro-partida-v">{ent ? ent.nombre : ''}</span>
                </div>
                <span className="ro-partida-hora">{L.horaSalida(resultado, solicitud)}</span>
              </div>
            </div>
            {resultado!.itinerario.length > 0 ? (
              <ol className="ro-res-list" aria-label="Orden del recorrido">
                {resultado!.itinerario.map((it) => {
                  const h = hover(it.id);
                  return (
                    <li
                      className="ro-res-row"
                      key={it.id}
                      onMouseEnter={h.onMouseEnter}
                      onMouseLeave={h.onMouseLeave}
                    >
                      <span className="ro-res-num" aria-hidden="true">
                        {it.orden}
                      </span>
                      <span className="ro-res-name">
                        <span className="ro-sr">{`Parada ${it.orden}: `}</span>
                        {it.nombre}
                        <span className="ro-res-zone">
                          {(idx[it.id] ? idx[it.id].zona : '') + ` · puntaje ${it.puntaje}`}
                        </span>
                      </span>
                      <span className="ro-res-time">
                        <span className="ro-sr">llegada </span>
                        {it.llegada}
                      </span>
                    </li>
                  );
                })}
              </ol>
            ) : (
              <p className="ro-note">{resultado!.mensaje}</p>
            )}
          </>
        )}
      </div>

      {!!errorCalculo && (
        <p className="ro-calc-err" role="alert">
          {errorCalculo}
        </p>
      )}
      <div className="ro-panel-foot">
        <div>
          <span className="ro-foot-n">
            {enRes
              ? `Puntaje ${resultado!.puntaje_total}`
              : `${nInteres} de ${candidatas.size} con interés`}
          </span>
          <span className={hintCls}>{hint}</span>
        </div>
        <button
          type="button"
          className="ro-btn"
          disabled={calc || !v.ok || enRes}
          aria-busy={calc}
          onClick={acciones.calcular}
        >
          {calc ? 'Calculando…' : 'Calcular ruta'}
        </button>
      </div>
    </aside>
  );
}
