/* Itinerario (bajo el mapa): aviso de descartadas · resumen · tabla responsiva.
   Columnas: Llegada · Subida · Caminata · Espera · Duración · Acumulado. */
import { USAR_MOCKS } from '../lib/api';
import * as L from '../lib/logic';
import type { Park, RouteRequest, RouteResponse } from '../types';

interface Props {
  park: Park;
  resultado: RouteResponse;
  solicitud: RouteRequest | null;
  seleccion: string[];
}

export default function Itinerario({ park, resultado, solicitud, seleccion }: Props) {
  const ent = L.entrada(park);
  const sinTiempo = resultado.estado === 'sin_tiempo' || resultado.itinerario.length === 0;
  const stale = !!solicitud && !L.mismaSeleccion(seleccion, solicitud.seleccion);

  /* Solo con mocks puede llegar una respuesta que no corresponde a la selección. */
  const esMock =
    USAR_MOCKS &&
    !!resultado._request &&
    !!solicitud &&
    !(
      resultado._request.fecha === solicitud.fecha &&
      resultado._request.hora_inicio === solicitud.hora_inicio &&
      L.mismoConjunto(resultado._request.seleccion, solicitud.seleccion)
    );

  return (
    <section
      id="ro-resultado"
      className="ro-panel ro-itin"
      aria-labelledby="ro-itin-title"
      style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)' }}
    >
      <div className="ro-panel-head">
        <h3 id="ro-itin-title" className="ro-panel-title">
          Itinerario
        </h3>
        <span className="ro-itin-ms">
          {`Calculado en ${resultado.calculo_ms} ms`}
          {resultado.resoluciones_milp > 0
            ? ` · ${L.plural(resultado.resoluciones_milp, 'resolución', 'resoluciones')} del MILP`
            : ''}
        </span>
      </div>
      <div className="ro-itin-body">
        {sinTiempo ? (
          <div className="ro-alert" role="note">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M12 3.5 22 20.5H2L12 3.5Z" />
              <path d="M12 10v4.5" />
              <path d="M12 17.6v.1" />
            </svg>
            <span>{resultado.mensaje}</span>
          </div>
        ) : (
          <>
            {resultado.estado === 'parcial' && resultado.descartadas.length > 0 && (
              <div className="ro-alert" role="note">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M12 3.5 22 20.5H2L12 3.5Z" />
                  <path d="M12 10v4.5" />
                  <path d="M12 17.6v.1" />
                </svg>
                <span>{L.avisoDescartadas(resultado.descartadas)}</span>
              </div>
            )}
            <p className="ro-sum">{L.resumen(resultado)}</p>
            {stale && (
              <p className="ro-note is-warn">
                La selección cambió desde este cálculo. Recalcula para actualizar el itinerario.
              </p>
            )}
            {esMock && (
              <p className="ro-note">
                Prototipo: esta es la respuesta de ejemplo del mock y no corresponde exactamente a
                tu selección. Con la API real, la ruta usa tus atracciones.
              </p>
            )}
            <div className="ro-table-wrap">
              <table className="ro-table">
                <caption className="ro-sr">Itinerario en orden de visita</caption>
                <thead>
                  <tr>
                    <th scope="col">
                      <span className="ro-sr">Orden</span>#
                    </th>
                    <th scope="col">Atracción</th>
                    <th scope="col">Llegada</th>
                    <th scope="col">Subida</th>
                    <th scope="col">Caminata</th>
                    <th scope="col">Espera</th>
                    <th scope="col">Duración</th>
                    <th scope="col">Acumulado</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="is-salida">
                    <td>
                      <span className="ro-num ro-num--ent" aria-hidden="true" />
                      <span className="ro-sr">Salida</span>
                    </td>
                    <td>{`Salida · ${ent ? ent.nombre : 'Entrada'}`}</td>
                    <td className="ro-td-llegada" data-label="Hora">
                      {L.horaSalida(resultado, solicitud)}
                    </td>
                    <td data-label="Subida">—</td>
                    <td data-label="Caminata">—</td>
                    <td data-label="Espera">—</td>
                    <td data-label="Duración">—</td>
                    <td data-label="Acumulado">0 min</td>
                  </tr>
                  {resultado.itinerario.map((it) => (
                    <tr key={it.id}>
                      <td>
                        <span className="ro-num">{it.orden}</span>
                      </td>
                      <td>{it.nombre}</td>
                      <td className="ro-td-llegada" data-label="Llegada">
                        {it.llegada}
                      </td>
                      <td data-label="Subida">{it.inicio_juego}</td>
                      <td data-label="Caminata">{it.caminata_min} min</td>
                      <td data-label="Espera">
                        {it.sin_dato_espera ? 'Sin registro de espera' : `${it.espera_min} min`}
                      </td>
                      <td data-label="Duración">{it.duracion_min} min</td>
                      <td data-label="Acumulado">{it.acumulado_min} min</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
