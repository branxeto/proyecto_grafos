/* Itinerario (bajo el mapa): resumen con etiqueta de método · tabla responsiva ·
   no incluidas. Columnas: Puntaje · Llegada · Subida · Caminata · Espera · Duración ·
   Acumulado. Estados sin_tiempo y sin_candidatas: aviso con el mensaje de la API. */
import { USAR_MOCKS } from '../lib/api';
import * as L from '../lib/logic';
import type { Park, Perfiles, RouteRequest, RouteResponse } from '../types';

interface Props {
  park: Park;
  perfiles: Perfiles;
  resultado: RouteResponse;
  solicitud: RouteRequest | null;
}

function IconoAviso() {
  return (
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
  );
}

export default function Itinerario({ park, perfiles, resultado, solicitud }: Props) {
  const ent = L.entrada(park);
  const hayRuta = resultado.estado === 'ok' && resultado.itinerario.length > 0;
  const etiqueta = L.etiquetaMetodo(resultado);
  const noInc = [...resultado.no_incluidas].sort(
    (a, b) => b.puntaje - a.puntaje || a.nombre.localeCompare(b.nombre, 'es'),
  );
  const nombrePerfil =
    perfiles.perfiles.find((p) => p.id === resultado.perfil)?.nombre ?? resultado.perfil;

  /* Solo con mocks puede llegar una respuesta que no corresponde a la solicitud. */
  const esMock =
    USAR_MOCKS &&
    !!resultado._request &&
    !!solicitud &&
    !L.mismaSolicitud(
      { ...resultado._request, perfil: resultado._request.perfil || L.PERFIL_DEFECTO },
      solicitud,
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
        <span className="ro-itin-ms">{`Calculado en ${resultado.calculo_ms} ms`}</span>
      </div>
      <div className="ro-itin-body">
        {!hayRuta ? (
          <div className="ro-alert" role="note">
            <IconoAviso />
            <span>
              {resultado.mensaje}
              {resultado.estado === 'sin_tiempo' &&
                ` Prueba una hora de inicio más temprana (${resultado.t_max_min} min disponibles).`}
              {resultado.estado === 'sin_candidatas' &&
                ' Sube el puntaje de al menos una atracción.'}
            </span>
          </div>
        ) : (
          <>
            <div className="ro-sum-row">
              <p className="ro-sum">{L.resumen(resultado)}</p>
              {etiqueta && (
                <span className={etiqueta.verificada ? 'ro-metodo is-ok' : 'ro-metodo is-aprox'}>
                  {etiqueta.texto}
                </span>
              )}
            </div>
            <p className="ro-note">
              {`${resultado.mensaje} Perfil: ${nombrePerfil}${solicitud?.puntajes ? ' (personalizado)' : ''}.`}
            </p>
            {esMock && (
              <p className="ro-note">
                Prototipo: esta es la respuesta de ejemplo del mock y no corresponde exactamente a
                tus preferencias. Con la API real, la ruta usa tus puntajes.
              </p>
            )}
            <div className="ro-table-wrap">
              <table className="ro-table ro-table--op">
                <caption className="ro-sr">Itinerario en orden de visita</caption>
                <thead>
                  <tr>
                    <th scope="col">
                      <span className="ro-sr">Orden</span>#
                    </th>
                    <th scope="col">Atracción</th>
                    <th scope="col">Puntaje</th>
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
                    <td data-label="Puntaje">—</td>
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
                      <td className="ro-td-puntaje" data-label="Puntaje">
                        {it.puntaje}
                      </td>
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

        {noInc.length > 0 && (
          <div className="ro-noinc">
            <p className="ro-res-sec">
              <span className="ro-desc-dot" aria-hidden="true" />
              {`No incluidas en la ruta óptima (${noInc.length})`}
            </p>
            <ul className="ro-noinc-list" aria-label="Atracciones no incluidas en la ruta óptima">
              {noInc.map((d) => (
                <li key={d.id} className="ro-noinc-row">
                  <span className="ro-noinc-name">{d.nombre}</span>
                  <span className="ro-noinc-p">
                    <span className="ro-sr">puntaje </span>
                    {d.puntaje}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
