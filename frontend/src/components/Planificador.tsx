/* Planificador: dueño del estado (park · fecha · hora · selección · modo · resultado …).
   Los demás componentes son presentacionales y reciben todo por props. */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { ESCENARIOS, USAR_MOCKS, getPark, postRoute, type Escenario } from '../lib/api';
import * as L from '../lib/logic';
import type { Acciones, Modo, Park, RouteRequest, RouteResponse } from '../types';
import Itinerario from './Itinerario';
import ListaAtracciones from './ListaAtracciones';
import MapaParque from './MapaParque';

type EscenarioSel = 'auto' | Escenario;

/** Tras esta espera, el estado Calculando muestra el texto secundario de paciencia. */
const ESPERA_LENTA_MS = 4000;

export default function Planificador() {
  const [park, setPark] = useState<Park | null>(null);
  const [errorCarga, setErrorCarga] = useState(false);
  const [fecha, setFecha] = useState('');
  const [hora, setHora] = useState('');
  const [seleccion, setSeleccion] = useState<string[]>([]);
  const [modo, setModo] = useState<Modo>('seleccion');
  const [resultado, setResultado] = useState<RouteResponse | null>(null);
  const [solicitud, setSolicitud] = useState<RouteRequest | null>(null);
  const [mensajeHora, setMensajeHora] = useState('');
  const [errorCalculo, setErrorCalculo] = useState('');
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [anuncio, setAnuncio] = useState('');
  const [escenario, setEscenario] = useState<EscenarioSel>('auto');
  /* N.º de atracciones en optimización cuando la espera supera ESPERA_LENTA_MS; null si no. */
  const [calculoLento, setCalculoLento] = useState<number | null>(null);
  const temporizadorLento = useRef<number | undefined>(undefined);

  const [debug] = useState(() => L.debugActivo());
  const calculoId = useRef(0);
  /* Los callbacks leen el estado vigente sin recrearse en cada render. El efecto corre
     después de cada render, antes de cualquier interacción del usuario. */
  const estado = useRef({ park, fecha, hora, seleccion, modo, escenario });
  useEffect(() => {
    estado.current = { park, fecha, hora, seleccion, modo, escenario };
  });

  useEffect(() => {
    let vivo = true;
    getPark()
      .then((p) => {
        if (!vivo) return;
        setPark(p);
        setFecha(p.fechas[0].fecha);
        setHora(p.fechas[0].apertura);
      })
      .catch(() => {
        if (vivo) setErrorCarga(true);
      });
    return () => {
      vivo = false;
    };
  }, []);

  const calcular = useCallback(() => {
    const s = estado.current;
    if (!s.park || s.modo === 'calculando') return;
    const v = L.validarHora(s.hora, L.buscarFecha(s.park, s.fecha));
    if (!v.ok || !s.seleccion.length) return;

    const req = L.construirSolicitud(s.fecha, s.hora, s.seleccion);
    const id = ++calculoId.current;
    const esc = USAR_MOCKS && debug && s.escenario !== 'auto' ? (s.escenario as Escenario) : undefined;

    setModo('calculando');
    setMensajeHora('');
    setErrorCalculo('');
    setHoverId(null);
    setAnuncio('Calculando ruta óptima…');
    setCalculoLento(null);
    window.clearTimeout(temporizadorLento.current);
    const n = req.seleccion.length;
    temporizadorLento.current = window.setTimeout(() => {
      if (id === calculoId.current) setCalculoLento(n);
    }, ESPERA_LENTA_MS);
    /* Sin timeout ni AbortController: el MILP puede tardar decenas de segundos. */
    const terminar = () => {
      window.clearTimeout(temporizadorLento.current);
      setCalculoLento(null);
    };

    const minimo = new Promise((r) => setTimeout(r, L.ANIM.minCalculo * 1000));
    Promise.all([postRoute(req, esc), minimo])
      .then(([res]) => {
        if (id !== calculoId.current) return;
        terminar();
        if (res.estado === 'hora_invalida') {
          setModo('seleccion');
          setResultado(null);
          setSolicitud(null);
          setMensajeHora(res.mensaje);
          setAnuncio(res.mensaje);
          return;
        }
        setModo('resultado');
        setResultado(res);
        setSolicitud(req);
        setAnuncio(
          res.estado === 'sin_tiempo'
            ? res.mensaje
            : `Ruta calculada: ${L.resumen(res)}.` +
                (res.estado === 'parcial' ? ` ${L.avisoDescartadas(res.descartadas)}` : ''),
        );
        if (L.esMovil()) {
          setTimeout(() => {
            document.getElementById('ro-mapa')?.scrollIntoView({
              behavior: L.prefiereMenosMovimiento() ? 'auto' : 'smooth',
              block: 'start',
            });
          }, 80);
        }
      })
      .catch((e: Error) => {
        if (id !== calculoId.current) return;
        terminar();
        setModo('seleccion');
        setErrorCalculo(e?.message || 'No se pudo calcular la ruta. Intenta de nuevo.');
        setAnuncio('No se pudo calcular la ruta.');
      });
  }, [debug]);

  useEffect(() => () => window.clearTimeout(temporizadorLento.current), []);

  const acciones = useMemo<Acciones>(
    () => ({
      fecha: (iso) => {
        if (estado.current.modo !== 'seleccion') return;
        setFecha(iso);
        setMensajeHora('');
      },
      hora: (v) => {
        if (estado.current.modo !== 'seleccion') return;
        setHora(v);
        setMensajeHora('');
      },
      toggle: (id) => {
        if (estado.current.modo !== 'seleccion') return;
        setSeleccion((sel) => L.toggleSeleccion(sel, id));
      },
      quitar: (id) => setSeleccion((sel) => L.quitar(sel, id)),
      calcular,
      editar: () => {
        setModo('seleccion');
        setResultado(null);
        setSolicitud(null);
        setErrorCalculo('');
        setAnuncio('Edición de la selección.');
      },
      hover: (id) => setHoverId((prev) => (prev === id ? prev : id)),
    }),
    [calcular],
  );

  const hayResultado = modo === 'resultado' && !!resultado;

  return (
    <section
      id="planificador"
      className="ro-plan"
      aria-labelledby="ro-plan-title"
      style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)' }}
    >
      <div className="ro-plan-head">
        <div>
          <h2 id="ro-plan-title" className="ro-h2">
            Arma tu recorrido.
          </h2>
        </div>
        <p className="ro-plan-lead">
          Elige fecha, hora y atracciones. El orden en que las marcas define la prioridad si el
          tiempo no alcanza.
        </p>
        {debug && USAR_MOCKS && (
          <div className="ro-debugbar" role="group" aria-label="Escenario de prueba">
            <span className="ro-debugbar-k">Escenario de prueba</span>
            {(['auto', ...ESCENARIOS] as EscenarioSel[]).map((e) => (
              <button
                key={e}
                type="button"
                className="ro-dbg"
                aria-pressed={escenario === e}
                onClick={() => setEscenario(e)}
              >
                {e === 'auto' ? 'Automático' : e}
              </button>
            ))}
          </div>
        )}
      </div>

      <p className="ro-sr" role="status" aria-live="polite">
        {anuncio}
        {modo === 'calculando' && calculoLento !== null ? ` ${L.textoCalculoLento(calculoLento)}` : ''}
      </p>

      {!park && !errorCarga && (
        <p className="ro-plan-state" role="status">
          Cargando datos del parque…
        </p>
      )}
      {errorCarga && (
        <p className="ro-plan-state" role="alert" style={{ color: 'var(--error)' }}>
          No se pudieron cargar los datos del parque.
        </p>
      )}

      {park && (
        <div className="ro-plan-grid">
          <ListaAtracciones
            park={park}
            fecha={fecha}
            hora={hora}
            seleccion={seleccion}
            modo={modo}
            resultado={resultado}
            solicitud={solicitud}
            mensajeHora={mensajeHora}
            errorCalculo={errorCalculo}
            acciones={acciones}
          />
          <div className="ro-plan-right">
            <MapaParque
              park={park}
              fecha={fecha}
              seleccion={seleccion}
              modo={modo}
              resultado={resultado}
              hoverId={hoverId}
              calculoLento={modo === 'calculando' ? calculoLento : null}
              debug={debug}
              acciones={acciones}
            />
            {hayResultado && (
              <Itinerario
                park={park}
                resultado={resultado!}
                solicitud={solicitud}
                seleccion={seleccion}
              />
            )}
          </div>
        </div>
      )}
    </section>
  );
}
