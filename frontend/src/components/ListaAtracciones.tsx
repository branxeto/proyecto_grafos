/* Panel 2.1: selección (fecha · hora · zonas) y, en modo resultado,
   "Atracciones seleccionadas" con el orden del recorrido y las descartadas.
   Presentacional: todo el estado viene del Planificador. */
import { useEffect, useRef, useState } from 'react';

import * as L from '../lib/logic';
import type { Acciones, Modo, Park, RouteRequest, RouteResponse } from '../types';

interface Props {
  park: Park;
  fecha: string;
  hora: string;
  seleccion: string[];
  modo: Modo;
  resultado: RouteResponse | null;
  solicitud: RouteRequest | null;
  mensajeHora: string;
  errorCalculo: string;
  acciones: Acciones;
}

export default function ListaAtracciones({
  park,
  fecha,
  hora,
  seleccion,
  modo,
  resultado,
  solicitud,
  mensajeHora,
  errorCalculo,
  acciones,
}: Props) {
  const [zonasAbiertas, setZonasAbiertas] = useState<Record<string, boolean>>({});
  const [movil] = useState(() => L.esMovil());
  const body = useRef<HTMLDivElement | null>(null);
  const modoPrev = useRef<Modo | undefined>(undefined);

  const enRes = modo === 'resultado' && !!resultado;
  const calc = modo === 'calculando';

  /* Al cambiar de modo (selección ↔ resultado) el contenido vuelve al inicio. */
  useEffect(() => {
    if (modoPrev.current !== undefined && modoPrev.current !== modo && modo !== 'calculando') {
      if (body.current) body.current.scrollTop = 0;
    }
    modoPrev.current = modo;
  }, [modo]);

  const f = L.buscarFecha(park, fecha);
  const v = L.validarHora(hora, f);
  const idx = L.indice(park);
  const ent = L.entrada(park);
  const n = seleccion.length;

  const hover = (id: string) => ({
    onMouseEnter: () => acciones.hover(id),
    onMouseLeave: () => acciones.hover(null),
  });

  const stale = enRes && !!solicitud && !L.mismaSeleccion(seleccion, solicitud.seleccion);

  let hint: string;
  let hintCls = 'ro-foot-hint';
  if (calc) hint = 'Calculando ruta óptima…';
  else if (enRes) {
    hint = stale ? 'Selección modificada · recalcula' : 'Edita la selección para cambiar fecha u hora';
    if (stale) hintCls += ' is-warn';
  } else if (!v.ok) hint = 'Revisa la hora de inicio';
  else if (n === 0) hint = 'Marca al menos una atracción';
  else hint = 'Orden de marcado = prioridad';

  const descartadasVigentes = enRes
    ? resultado!.descartadas.filter((d) => seleccion.indexOf(d.id) >= 0)
    : [];

  return (
    <aside
      className="ro-panel ro-list-panel"
      aria-labelledby="ro-list-title"
      style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)' }}
    >
      <div className="ro-panel-head">
        <h3 id="ro-list-title" className="ro-panel-title">
          {enRes ? 'Atracciones seleccionadas' : 'Lista de atracciones'}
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

            {L.agrupar(park).map((g, gi) => {
              const expanded = Object.prototype.hasOwnProperty.call(zonasAbiertas, g.nombre)
                ? zonasAbiertas[g.nombre]
                : !movil;
              const nz = g.nodos.filter((nd) => seleccion.indexOf(nd.id) >= 0).length;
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
                      aria-label={
                        nz
                          ? `${nz} de ${g.nodos.length} seleccionadas`
                          : `${g.nodos.length} atracciones`
                      }
                    >
                      {nz ? `${nz}/${g.nodos.length}` : String(g.nodos.length)}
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
                      {g.nodos.map((nd) => {
                        const i = seleccion.indexOf(nd.id);
                        const on = i >= 0;
                        const esp = L.espera(nd, fecha);
                        const est = L.esEstacion(nd);
                        const h = hover(nd.id);
                        return (
                          <li key={nd.id}>
                            <label
                              className={on ? 'ro-row is-on' : 'ro-row'}
                              onMouseEnter={h.onMouseEnter}
                              onMouseLeave={h.onMouseLeave}
                            >
                              <input
                                type="checkbox"
                                className="ro-check"
                                checked={on}
                                disabled={calc}
                                onChange={() => acciones.toggle(nd.id)}
                                onFocus={h.onMouseEnter}
                                onBlur={h.onMouseLeave}
                              />
                              <span className="ro-box" aria-hidden="true">
                                {on ? String(i + 1) : ''}
                              </span>
                              <span className="ro-row-name">
                                {est && (
                                  <span
                                    className="ro-station"
                                    title="Estación de tren"
                                    aria-hidden="true"
                                  />
                                )}
                                <span>{nd.nombre}</span>
                                <span className="ro-sr">
                                  {(est ? ' (estación de tren)' : '') +
                                    (on ? `, orden ${i + 1}` : '')}
                                </span>
                              </span>
                              {esp === null ? (
                                <span className="ro-tag">Sin registro de espera</span>
                              ) : (
                                <span className="ro-wait">{esp} min</span>
                              )}
                            </label>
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
                  ? `${L.fechaCorta(solicitud.fecha)} · inicio ${solicitud.hora_inicio}`
                  : ''}
              </span>
              <button type="button" className="ro-btn2" onClick={acciones.editar}>
                Editar selección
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
                      <span className="ro-res-zone">{idx[it.id] ? idx[it.id].zona : ''}</span>
                    </span>
                    <span className="ro-res-time">
                      <span className="ro-sr">llegada </span>
                      {it.llegada}
                    </span>
                  </li>
                );
              })}
            </ol>
            {descartadasVigentes.length > 0 && (
              <>
                <p className="ro-res-sec">{`Fuera de tiempo (${descartadasVigentes.length})`}</p>
                <ul className="ro-res-list" aria-label="Atracciones fuera de tiempo">
                  {descartadasVigentes.map((d) => {
                    const h = hover(d.id);
                    return (
                      <li
                        className="ro-desc-row"
                        key={d.id}
                        onMouseEnter={h.onMouseEnter}
                        onMouseLeave={h.onMouseLeave}
                      >
                        <span className="ro-desc-dot" aria-hidden="true" />
                        <span className="ro-desc-name">
                          {d.nombre}
                          <span className="ro-desc-tag">Fuera de tiempo</span>
                        </span>
                        <button
                          type="button"
                          className="ro-quitar"
                          aria-label={`Quitar ${d.nombre} de la selección`}
                          onClick={() => acciones.quitar(d.id)}
                        >
                          Quitar
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </>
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
          <span className="ro-foot-n">{L.plural(n, 'seleccionada', 'seleccionadas')}</span>
          <span className={hintCls}>{hint}</span>
        </div>
        <button
          type="button"
          className="ro-btn"
          disabled={calc || !v.ok || n === 0}
          aria-busy={calc}
          onClick={acciones.calcular}
        >
          {calc ? 'Calculando…' : 'Calcular ruta'}
        </button>
      </div>
    </aside>
  );
}
