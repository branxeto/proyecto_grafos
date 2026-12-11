/* Planificador: dueño del estado (park · perfiles · fecha · hora · perfil · ajustes de
   puntaje · modo · resultado …). Los demás componentes son presentacionales y reciben
   todo por props. */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import {
  ESCENARIOS,
  USAR_MOCKS,
  getPark,
  getPerfiles,
  postRoute,
  type Escenario,
} from '../lib/api';
import * as L from '../lib/logic';
import type { Acciones, Modo, Park, Perfiles, Puntajes, RouteRequest, RouteResponse } from '../types';
import Itinerario from './Itinerario';
import ListaAtracciones from './ListaAtracciones';
import MapaParque from './MapaParque';

type EscenarioSel = 'auto' | Escenario;

/** Estado del cálculo en curso: segundos transcurridos y, pasado ESPERA_LENTA_MS, el n.º
    de atracciones en optimización (null antes). */
export interface Progreso {
  segundos: number;
  lento: number | null;
}

export default function Planificador() {
  const [park, setPark] = useState<Park | null>(null);
  const [perfiles, setPerfiles] = useState<Perfiles | null>(null);
  const [errorCarga, setErrorCarga] = useState(false);
  const [fecha, setFecha] = useState('');
  const [hora, setHora] = useState('');
  const [perfil, setPerfil] = useState(L.PERFIL_DEFECTO);
  const [ajustes, setAjustes] = useState<Puntajes>({});
  const [modo, setModo] = useState<Modo>('seleccion');
  const [resultado, setResultado] = useState<RouteResponse | null>(null);
  const [solicitud, setSolicitud] = useState<RouteRequest | null>(null);
  const [mensajeHora, setMensajeHora] = useState('');
  const [errorCalculo, setErrorCalculo] = useState('');
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [focoId, setFocoId] = useState<{ id: string; n: number } | null>(null);
  const [anuncio, setAnuncio] = useState('');
  const [escenario, setEscenario] = useState<EscenarioSel>('auto');
  const [progreso, setProgreso] = useState<Progreso | null>(null);
  const reloj = useRef<number | undefined>(undefined);

  const [debug] = useState(() => L.debugActivo());
  const calculoId = useRef(0);

  const base = useMemo(() => L.puntajesPerfil(perfiles, perfil), [perfiles, perfil]);
  const puntajes = useMemo(() => L.puntajesEfectivos(base, ajustes), [base, ajustes]);
  const candidatas = useMemo(
    () => (park && perfiles ? L.candidatas(park, perfiles, fecha) : new Set<string>()),
    [park, perfiles, fecha],
  );
  const nInteres = useMemo(
    () => [...candidatas].filter((id) => (puntajes[id] ?? 0) > 0).length,
    [candidatas, puntajes],
  );

  /* Los callbacks leen el estado vigente sin recrearse en cada render. El efecto corre
     después de cada render, antes de cualquier interacción del usuario. */
  const estado = useRef({ park, fecha, hora, perfil, ajustes, base, modo, escenario, nInteres });
  useEffect(() => {
    estado.current = { park, fecha, hora, perfil, ajustes, base, modo, escenario, nInteres };
  });

  useEffect(() => {
    let vivo = true;
    Promise.all([getPark(), getPerfiles()])
      .then(([p, pf]) => {
        if (!vivo) return;
        setPark(p);
        setPerfiles(pf);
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

  const pararReloj = () => {
    window.clearInterval(reloj.current);
    setProgreso(null);
  };

  const calcular = useCallback(() => {
    const s = estado.current;
    if (!s.park || s.modo === 'calculando') return;
    const v = L.validarHora(s.hora, L.buscarFecha(s.park, s.fecha));
    if (!v.ok) return;

    const req = L.construirSolicitud(s.fecha, s.hora, s.perfil, s.ajustes);
    const id = ++calculoId.current;
    const esc = USAR_MOCKS && debug && s.escenario !== 'auto' ? (s.escenario as Escenario) : undefined;

    setModo('calculando');
    setMensajeHora('');
    setErrorCalculo('');
    setHoverId(null);
    setAnuncio('Calculando ruta óptima…');

    /* Contador de segundos; pasado ESPERA_LENTA_MS se añade el texto de paciencia. */
    const t0 = performance.now();
    const n = s.nInteres;
    window.clearInterval(reloj.current);
    setProgreso({ segundos: 0, lento: null });
    reloj.current = window.setInterval(() => {
      if (id !== calculoId.current) return;
      const ms = performance.now() - t0;
      setProgreso({ segundos: Math.floor(ms / 1000), lento: ms > L.ESPERA_LENTA_MS ? n : null });
    }, 250);

    const minimo = new Promise((r) => setTimeout(r, L.ANIM.minCalculo * 1000));
    Promise.all([postRoute(req, esc), minimo])
      .then(([res]) => {
        if (id !== calculoId.current) return;
        pararReloj();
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
        setAnuncio(res.estado === 'ok' ? `Ruta calculada: ${L.resumen(res)}.` : res.mensaje);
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
        pararReloj();
        setModo('seleccion');
        setErrorCalculo(e?.message || 'No se pudo calcular la ruta. Intenta de nuevo.');
        setAnuncio('No se pudo calcular la ruta.');
      });
  }, [debug]);

  useEffect(() => () => window.clearInterval(reloj.current), []);

  const acciones = useMemo<Acciones>(() => {
    const editable = () => estado.current.modo === 'seleccion';
    return {
      fecha: (iso) => {
        if (!editable()) return;
        setFecha(iso);
        setMensajeHora('');
      },
      hora: (v) => {
        if (!editable()) return;
        setHora(v);
        setMensajeHora('');
      },
      perfil: (p) => {
        if (!editable()) return;
        setPerfil(p);
        setAjustes({});
      },
      puntaje: (id, valor) => {
        if (!editable()) return;
        setAjustes((a) => L.ajustar(estado.current.base, a, id, valor));
      },
      restablecer: () => {
        if (!editable()) return;
        setAjustes({});
      },
      foco: (id) => {
        if (!editable()) return;
        setFocoId((prev) => ({ id, n: (prev?.n ?? 0) + 1 }));
      },
      calcular,
      editar: () => {
        setModo('seleccion');
        setResultado(null);
        setSolicitud(null);
        setErrorCalculo('');
        setAnuncio('Edición de las preferencias.');
      },
      hover: (id) => setHoverId((prev) => (prev === id ? prev : id)),
    };
  }, [calcular]);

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
          Elige fecha, hora y un perfil; ajusta cuánto te interesa cada atracción (0–10). El
          algoritmo maximiza el puntaje total en el tiempo disponible.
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
        {modo === 'calculando' && progreso?.lento != null
          ? ` ${L.textoCalculoLento(progreso.lento)}`
          : ''}
      </p>

      {(!park || !perfiles) && !errorCarga && (
        <p className="ro-plan-state" role="status">
          Cargando datos del parque…
        </p>
      )}
      {errorCarga && (
        <p className="ro-plan-state" role="alert" style={{ color: 'var(--error)' }}>
          No se pudieron cargar los datos del parque.
        </p>
      )}

      {park && perfiles && (
        <div className="ro-plan-grid">
          <ListaAtracciones
            park={park}
            perfiles={perfiles}
            fecha={fecha}
            hora={hora}
            perfil={perfil}
            ajustes={ajustes}
            puntajes={puntajes}
            candidatas={candidatas}
            nInteres={nInteres}
            modo={modo}
            resultado={resultado}
            solicitud={solicitud}
            mensajeHora={mensajeHora}
            errorCalculo={errorCalculo}
            foco={focoId}
            acciones={acciones}
          />
          <div className="ro-plan-right">
            <MapaParque
              park={park}
              fecha={fecha}
              puntajes={puntajes}
              candidatas={candidatas}
              modo={modo}
              resultado={resultado}
              hoverId={hoverId}
              progreso={modo === 'calculando' ? progreso : null}
              debug={debug}
              acciones={acciones}
            />
            {hayResultado && (
              <Itinerario park={park} perfiles={perfiles} resultado={resultado!} solicitud={solicitud} />
            )}
          </div>
        </div>
      )}
    </section>
  );
}
