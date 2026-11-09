/* RutaOverlay: flechas rectas entre nodos consecutivos según `tramos`.
   Mismo viewBox que el mapa (737×757). El trazo y los chevrones se animan con CSS
   (animation-delay por tramo); el pulso de luz recorre la ruta con Web Animations API. */
import { useEffect, useRef } from 'react';

import * as L from '../lib/logic';
import type { Park, RouteResponse } from '../types';

interface Props {
  park: Park;
  resultado: RouteResponse | null;
  tramoActivo: number;
  alHoverTramo: (k: number) => void;
}

export default function RutaOverlay({ park, resultado, tramoActivo, alHoverTramo }: Props) {
  const pulso = useRef<SVGCircleElement | null>(null);
  const geo = L.geometriaTramos(park, resultado);
  const firma = geo.map((g) => `${g.desde}>${g.hacia}`).join('|');

  useEffect(() => {
    const el = pulso.current;
    if (!el || !geo.length || !el.animate || L.prefiereMenosMovimiento()) return;
    const A = L.ANIM;
    const n = geo.length;
    const pts: [number, number][] = [[geo[0].ax, geo[0].ay], ...geo.map((g): [number, number] => [g.bx, g.by])];
    const frames = pts.map((p, i) => ({
      offset: i / n,
      transform: `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`,
      easing: 'cubic-bezier(.4,0,.6,1)',
    }));
    const dur = Math.max(n * A.pulsoPorTramo, 2.4) * 1000;
    const delay = (A.inicio + n * A.tramo + 0.25) * 1000;
    const anims = [
      el.animate(frames, { duration: dur, delay, iterations: Infinity }),
      el.animate(
        [{ opacity: 0 }, { opacity: 1, offset: 0.04 }, { opacity: 1, offset: 0.94 }, { opacity: 0 }],
        { duration: dur, delay, iterations: Infinity },
      ),
    ];
    return () => anims.forEach((a) => a.cancel());
    // La firma identifica la ruta dibujada: con la misma ruta no se reinicia la animación.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [firma]);

  return (
    <div style={{ position: 'absolute', inset: 0, zIndex: 1 }}>
      <svg className="ro-route" viewBox="0 0 737 757" aria-hidden="true">
        <defs>
          <filter id="ro-glow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="5" />
          </filter>
          <filter id="ro-glow-s" x="-60%" y="-60%" width="220%" height="220%">
            <feGaussianBlur stdDeviation="2.2" />
          </filter>
          <radialGradient id="ro-pulso-g">
            <stop offset="0" stopColor="#e9fffc" />
            <stop offset=".4" stopColor="#5cc6bd" />
            <stop offset="1" stopColor="#5cc6bd" stopOpacity="0" />
          </radialGradient>
          {geo.map((g) => (
            <linearGradient
              key={g.k}
              id={`ro-trazo-${g.k}`}
              gradientUnits="userSpaceOnUse"
              x1={g.x1}
              y1={g.y1}
              x2={g.x2}
              y2={g.y2}
            >
              <stop offset="0" stopColor="#5cc6bd" stopOpacity=".35" />
              <stop offset="1" stopColor="#5cc6bd" stopOpacity="1" />
            </linearGradient>
          ))}
        </defs>
        {geo.map((g) => {
          const c = g.chev;
          const chevD = `M${-c} ${(-c * 0.6).toFixed(2)} L0 0 L${-c} ${(c * 0.6).toFixed(2)}`;
          return (
            <g
              key={g.k}
              className={`ro-tramo${tramoActivo === g.k ? ' is-hot' : ''}`}
              style={
                {
                  '--len': g.len,
                  '--d': `${g.delay}s`,
                  '--dc': `${g.chevDelay}s`,
                } as React.CSSProperties
              }
            >
              <line
                className="ro-arrow-halo"
                x1={g.x1}
                y1={g.y1}
                x2={g.x2}
                y2={g.y2}
                filter="url(#ro-glow)"
              />
              <line
                className="ro-arrow-line"
                x1={g.x1}
                y1={g.y1}
                x2={g.x2}
                y2={g.y2}
                stroke={`url(#ro-trazo-${g.k})`}
              />
              <g className="ro-chev" transform={`translate(${g.x2} ${g.y2}) rotate(${g.ang})`}>
                <path className="ro-chev-glow" d={chevD} filter="url(#ro-glow-s)" />
                <path className="ro-chev-core" d={chevD} />
              </g>
              <line
                className="ro-arrow-hit"
                x1={g.x1}
                y1={g.y1}
                x2={g.x2}
                y2={g.y2}
                onMouseEnter={() => alHoverTramo(g.k)}
                onMouseLeave={() => alHoverTramo(0)}
              />
            </g>
          );
        })}
        <circle
          className="ro-pulse"
          r="7"
          cx="0"
          cy="0"
          fill="url(#ro-pulso-g)"
          ref={pulso}
        />
      </svg>
    </div>
  );
}
