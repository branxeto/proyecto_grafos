/* Hero (§3): video en loop + overlay de atardecer + loader.
   Escritorio: hero_loop_blur. Móvil (≤820px): hero_loop_mobile.
   Con prefers-reduced-motion o ahorro de datos: solo el póster. */
import { useCallback, useEffect, useRef, useState } from 'react';

import { ahorroDatos, esMovil, prefiereMenosMovimiento } from '../lib/logic';

export default function Hero() {
  /* El entorno se consulta una sola vez: decide la fuente del video y si solo va el póster. */
  const [entorno] = useState(() => ({
    movil: esMovil(),
    soloPoster: prefiereMenosMovimiento() || ahorroDatos(),
  }));
  const { movil, soloPoster } = entorno;
  /* Sin video no hay nada que esperar: la UI entra ya visible. */
  const [ready, setReady] = useState(entorno.soloPoster);
  const temporizador = useRef<number | undefined>(undefined);

  const marcarListo = useCallback(() => setReady(true), []);

  /* Red de seguridad: si el video no llega a `canplay`, la UI aparece a los 2,5 s. */
  useEffect(() => {
    if (soloPoster) return;
    temporizador.current = window.setTimeout(marcarListo, 2500);
    return () => window.clearTimeout(temporizador.current);
  }, [marcarListo, soloPoster]);

  const videoRef = useCallback(
    (el: HTMLVideoElement | null) => {
      if (!el) return;
      el.muted = true;
      el.defaultMuted = true;
      el.loop = true;
      el.playsInline = true;
      el.setAttribute('muted', '');
      el.setAttribute('playsinline', '');
      el.setAttribute('loop', '');
      el.addEventListener('canplay', marcarListo, { once: true });
      if (el.readyState >= 3) marcarListo();
      const p = el.play();
      if (p && p.catch) p.catch(() => {});
    },
    [marcarListo],
  );

  const base = movil ? '/assets/hero_loop_mobile' : '/assets/hero_loop_blur';

  return (
    <div style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)' }}>
      <div
        className={ready ? 'ro-loader is-done' : 'ro-loader'}
        role="status"
        aria-live="polite"
        aria-label="Cargando"
      >
        <div className="ro-dot" />
      </div>

      <section className="ro-hero" aria-label="Presentación">
        <div className="ro-poster" aria-hidden="true" />
        {!soloPoster && (
          <video
            className="ro-video"
            ref={videoRef}
            poster="/assets/hero_poster.jpg"
            preload="auto"
            aria-hidden="true"
            tabIndex={-1}
          >
            <source src={`${base}.webm`} type="video/webm" />
            <source src={`${base}.mp4`} type="video/mp4" />
          </video>
        )}
        <div className="ro-overlay" aria-hidden="true" />

        <div className={ready ? 'ro-ui is-on' : 'ro-ui'}>
          <header className="ro-header">
            <a className="ro-logo-link" href="#planificador" aria-label="Ruta Óptima — inicio">
              <svg
                className="ro-logo"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 260 48"
                role="img"
                aria-label="Ruta Óptima"
              >
                <g
                  fill="none"
                  stroke="#f5efe2"
                  strokeWidth="2.4"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path
                    d="M9 37C17 45 23 33 29 35S43 27 39 13"
                    strokeOpacity=".35"
                    strokeDasharray="2.2 3.6"
                  />
                  <circle cx="9" cy="37" r="4.2" fill="#5cc6bd" stroke="none" />
                  <path d="M12.4 33.6 32.6 13.4" stroke="#5cc6bd" />
                  <path d="M25.2 12.6h7.9v7.9" stroke="#5cc6bd" />
                  <circle cx="39" cy="9" r="3.4" />
                </g>
                <text
                  x="58"
                  y="34"
                  fontFamily="Antonio, 'Arial Narrow', sans-serif"
                  fontSize="28"
                  letterSpacing="1.2"
                  fill="#f5efe2"
                >
                  RUTA ÓPTIMA
                </text>
              </svg>
            </a>
            <a className="ro-pill" href="#planificador">
              Calcula tu ruta
            </a>
          </header>

          <div className="ro-center">
            <h1 className="ro-h1">Más parque, menos fila.</h1>
            <p className="ro-sub">Disneyland Park · Marne-la-Vallée, Francia</p>
            <p className="ro-desc">32 atracciones · 5 zonas · un algoritmo que optimiza tu visita</p>
            <a className="ro-circle" href="#planificador" aria-label="Ir al planificador">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M12 4v16" />
                <path d="M5.5 13.5 12 20l6.5-6.5" />
              </svg>
            </a>
          </div>

          <a className="ro-corner" href="#planificador">
            <span>Calcula tu ruta óptima</span>
            <span className="ro-corner-div" aria-hidden="true" />
            <span className="ro-corner-muted">Desliza ↓</span>
          </a>
        </div>
      </section>
    </div>
  );
}
