# Ruta Óptima — prototipo de la landing (listo para portar a React + Vite + TypeScript)

Demo académico (UDP · Grafos y Algoritmos) que calcula la ruta óptima de visita en
Disneyland Park (París). Proyecto académico sin afiliación con The Walt Disney Company ·
Datos: themeparks.wiki · Mapa derivado de © OpenStreetMap contributors (ODbL).

Este directorio es el prototipo funcional hecho en el lienzo de diseño. Cada bloque es un
componente independiente (`*.dc.html`), la lógica y el acceso a datos están en módulos
separados y todos los assets se referencian por ruta relativa.

---

## 1. Estructura de archivos

```
project/
├── Main.dc.html               Página completa = App.tsx (Hero + Planificador + Footer)
├── Hero.dc.html               Bloque 1: video, overlay, titular, loader
├── Planificador.dc.html       Bloque 2: contenedor con ESTADO (fecha, hora, selección, modo, resultado)
├── ListaAtracciones.dc.html   Panel 2.1: selección → "Atracciones seleccionadas"
├── MapaParque.dc.html         Panel 2.2: ilustración + aristas + nodos + tarjeta + estados
├── RutaOverlay.dc.html        Flechas de la ruta (SVG) + pulso de luz
├── Itinerario.dc.html         Bajo el mapa: aviso de descartadas, resumen y tabla
├── Footer.dc.html             Pie de página obligatorio
├── styles/
│   ├── tokens.css             Variables de diseño (color, tipografía, --u, radios, sombras)
│   └── components.css         Estilos por componente (prefijo .ro-), móvil y reduced-motion
├── lib/
│   ├── logic.js               RutaLogic: validación de hora, tiempo disponible, orden de
│   │                          selección, esEstacion, resumen, geometría de flechas…
│   └── api.js                 RutaApi: getPark(), postRoute()  ← MOCK (ver §4)
├── assets/                    (ver §6)
└── README.md
```

Equivalencia propuesta en Vite:

| Prototipo | React + Vite + TS |
|---|---|
| `Main.dc.html` | `src/App.tsx` |
| `Hero.dc.html` … `Footer.dc.html` | `src/components/Hero.tsx` … `Footer.tsx` |
| `styles/tokens.css` | `src/styles/tokens.css` (importado en `main.tsx`) |
| `styles/components.css` | `src/styles/components.css` o un `.css` por componente |
| `lib/logic.js` | `src/lib/logic.ts` |
| `lib/api.js` | `src/lib/api.ts` |
| `assets/*` | `public/assets/*` → se sirven en `/assets/...` |

Rutas de assets: en el prototipo se usan rutas relativas al artboard (`assets/…`, y en CSS
`../assets/…`). En Vite, con los archivos en `public/assets`, pasan a `/assets/…` en TSX y
`url('/assets/…')` en CSS. La base de los datos está en una sola constante (`ASSET_BASE`,
en `lib/api.js`).

Elementos propios del lienzo que **no** se portan: `support.js`, `<x-dc>`, `<helmet>`,
`data-props`, `<sc-for>` (→ `.map()`), `<sc-if>` (→ `&&`), `<dc-import>` (→ `<Componente />`),
`{{hueco}}` (→ `{valor}`), `class` (→ `className`), `class Component extends DCLogic`
(→ componente funcional con `useState`/`useEffect`).

## 2. Componentes y props

| Componente | Estado propio | Props (desde el Planificador) |
|---|---|---|
| **Hero** | `ready` (loader) | — |
| **Planificador** | `park, fecha, hora, seleccion[], modo, resultado, solicitud, mensajeHora, errorCalculo, hoverId, escenario, debug` | — |
| **ListaAtracciones** | `zonasAbiertas` (acordeón) | `park, fecha, hora, seleccion, modo, resultado, solicitud, mensajeHora, errorCalculo, acciones` |
| **MapaParque** | `hover` (tarjeta), `osmOn` (debug) | `park, fecha, seleccion, modo, resultado, hoverId, debug, acciones` |
| **RutaOverlay** | animaciones WAAPI | `park, resultado, tramoActivo, alHoverTramo(k)` |
| **Itinerario** | — | `park, resultado, solicitud, seleccion` |
| **Footer** | — | — |

`modo`: `'seleccion' | 'calculando' | 'resultado'`.
`acciones` (estables): `fecha(iso)`, `hora(hhmm)`, `toggle(id)`, `quitar(id)`, `calcular()`,
`editar()`, `hover(id | null)`.

Sin props (artboard suelto en el lienzo), ListaAtracciones, MapaParque, RutaOverlay e
Itinerario cargan datos de ejemplo para poder verse solos. En React ese modo demo se elimina.

## 3. Contrato de datos

Coordenadas: `x, y` de cada nodo están normalizadas (0–1) al encuadre del mapa
`viewBox 0 0 737 757` (`mapa-parque.svg` y `osm_base_alineada.png`). Posición en pantalla:
`left = x·100 %`, `top = y·100 %` de la caja del mapa (aspect-ratio 737/757).

```ts
// GET /api/park  (hoy: assets/park.json)
export interface Park {
  parque: { nombre: string; ubicacion: string; entrada_id: string };
  fechas: FechaHorario[];
  nodos: Nodo[];          // 37 (1 entrada + 36 seleccionables)
  aristas: Arista[];      // 39, no dirigidas
}
export interface FechaHorario { fecha: string /* YYYY-MM-DD */; apertura: string /* HH:mm */; cierre: string /* HH:mm */ }
export interface Nodo {
  id: string;
  nombre: string;
  zona: 'Main Street U.S.A.' | 'Frontierland' | 'Adventureland' | 'Fantasyland' | 'Discoveryland';
  lat: number; lon: number;
  x: number; y: number;                 // 0–1, encuadre 737×757
  es_entrada: boolean;                  // nodo origen s del modelo (no seleccionable)
  sin_dato_espera: boolean;
  esperas: Record<string, number>;      // fecha -> minutos; puede faltar una fecha
  tipo?: 'atraccion' | 'estacion';      // FUTURO: hoy se infiere con esEstacion(nodo)
}
export interface Arista { a: string; b: string; minutos: number }   // caminata

// POST /api/route
export interface RouteRequest {
  fecha: string;                 // YYYY-MM-DD
  hora_inicio: string;           // HH:mm, debe estar en [apertura, cierre)
  seleccion: string[];           // ids en ORDEN de selección = prioridad de descarte
}
export interface RouteResponse {
  estado: 'ok' | 'parcial' | 'hora_invalida';
  mensaje: string;
  t_max_min: number | null;      // null en hora_invalida
  tiempo_total_min: number;
  calculo_ms: number;
  itinerario: ItinerarioItem[];  // [] en hora_invalida
  tramos: Tramo[];               // entrada → 1 → 2 → …
  descartadas: { id: string; nombre: string }[];
  _request?: RouteRequest;       // SOLO en los JSON de ejemplo; la API real no lo envía
}
export interface ItinerarioItem {
  orden: number; id: string; nombre: string; desde_id: string;
  llegada: string;               // HH:mm (ver nota)
  caminata_min: number; espera_min: number; duracion_min: number; acumulado_min: number;
}
export interface Tramo { desde: string; hacia: string; minutos: number }
```

Cómo usa la UI estos campos:

- Hora inválida: el cliente valida `[apertura, cierre)` y deshabilita el botón. Si aun así
  la API responde `hora_invalida`, `mensaje` se muestra junto al campo de hora.
- Resumen: `"{n} atracciones · {tiempo_total_min} de {t_max_min} min · término estimado {hh:mm}"`,
  donde término = `llegada` de la última parada + su `duracion_min`.
- `parcial`: aviso con todos los `descartadas[].nombre`.
- Hora de salida = `llegada − espera_min − caminata_min` de la primera parada.
- Nota sobre `llegada`: en los JSON equivale al inicio de la atracción **después** de la
  espera (p. ej. Hyperspace: 10:04 + 9 min de caminata + 22 de espera = 10:35). La UI la
  rotula "Llegada" según la especificación; si se quiere la llegada física habría que
  restar `espera_min` o renombrar el campo en la API.
- `duracion_min` es 3 en todas las paradas; la tarjeta del mapa usa `RutaLogic.DURACION_MIN = 3`
  para atracciones aún no calculadas.

## 4. Mock vs. API real

Todo el acceso a datos pasa por `lib/api.js`; los componentes no hacen `fetch`.

| Función | Hoy (mock) | Producción |
|---|---|---|
| `getPark()` | lee `assets/park.json` | `GET /api/park` |
| `postRoute(request)` | elige un `route_*.json` (abajo) | `POST /api/route` con `request` como JSON |

Reglas del mock (§4.6):
1. Hora fuera del horario de la fecha → `route_hora_invalida.json`.
2. `fecha` y conjunto de `seleccion` iguales a `route_parcial._request` → `route_parcial.json`.
3. Cualquier otro caso → `route_ok.json`.

Por eso, con una selección distinta a la del ejemplo, el itinerario no corresponde a lo
marcado; el Itinerario lo indica con una nota de "Prototipo".

Al conectar la API real:
- Reemplazar el cuerpo de `getPark` y `postRoute` por `fetch('/api/park')` y
  `fetch('/api/route', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request) })`.
- Eliminar `MOCK`, `assetUrl`/`__resources` y el parámetro `escenario`.
- Eliminar la nota de "Prototipo" del Itinerario (depende de `_request`).
- Errores de red/HTTP: hoy se muestran como "No se pudo calcular la ruta. Intenta de nuevo."
  bajo el botón.

Modo debug: **solo con `?debug=1`** en la URL (`RutaLogic.debugActivo()`). Muestra el
selector "Escenario de prueba" (Automático / ok / parcial / hora_invalida) y el botón
"Superponer OSM 40%" para validar que cada nodo cae sobre su atracción.

## 5. Estados y animación

- **Calculando** (≥ 1,2 s aunque la respuesta llegue antes): mapa atenuado, barrido de
  luz, nodos seleccionados pulsando en secuencia y aviso "Calculando ruta óptima…" (más
  `aria-live`).
- **Resultado**: red de aristas al 10 %. Flechas rectas por tramo (según
  `ruta-flecha-referencia.svg`): línea de 2,2 px con gradiente direccional 35 %→100 %, halo,
  chevrón abierto separado del nodo destino, trazo secuencial de 0,9 s por tramo y luego un
  pulso de luz que recorre la ruta en loop. Los nodos del itinerario aparecen en turquesa con
  su número al terminar su tramo, y las descartadas llevan contorno `--alerta` discontinuo.
- Tiempos centralizados en `RutaLogic.ANIM` (`inicio`, `tramo`, `pulsoPorTramo`, `minCalculo`).
- `prefers-reduced-motion`: sin video (queda el póster), sin trazo, barrido, pulsos ni
  anillos; la ruta aparece directa.
- Áreas de clic de los nodos: diámetro ≤ distancia al vecino más cercano
  (`RutaLogic.distanciasMinimas`), así nunca se superponen (p. ej. Pinocchio / Blanche-Neige).

## 6. Assets

| Archivo | Uso | Origen |
|---|---|---|
| `assets/hero_loop_blur.webm`, `.mp4` | Fondo del hero (loop 9 s, sin audio) | Proyecto |
| `assets/hero_poster.jpg` | Póster del video / fondo con reduced-motion | Proyecto |
| `assets/mapa-parque.svg` | Ilustración del mapa, viewBox 0 0 737 757 | Trazada de OSM (ODbL) |
| `assets/osm_base_alineada.png` | Plano base (solo debug, superposición al 40 %) | © OpenStreetMap contributors (ODbL) |
| `assets/park.json` | Mock de `GET /api/park` | themeparks.wiki + OSM |
| `assets/route_ok.json`, `route_parcial.json`, `route_hora_invalida.json` | Mocks de `POST /api/route` | Algoritmo del proyecto |
| `assets/ruta-optima-logo.svg`, `ruta-optima-mark.svg` | Logo e isotipo. En la página van en línea para que el wordmark use Antonio. | Proyecto |

Fuentes (Google Fonts, en `index.html`): Antonio 400 · Manrope 400/500/600.

## 7. Accesibilidad (§5)

- Todos los controles son elementos nativos: `<button>` (nodos del mapa con `aria-pressed`;
  en resultado, `aria-disabled`), `<input type="checkbox">`, `<input type="time">`.
- Foco visible en turquesa. Los nodos del mapa son navegables con Tab y se activan con
  Espacio o Enter; al enfocarlos aparece su tarjeta.
- `aria-live` para el estado del cálculo y para el error de hora (`aria-invalid` en el campo).
- La tabla del itinerario es un `<table>` real; en anchos estrechos se presenta como
  tarjetas, con rótulos tomados de `data-label`.
- Contraste AA sobre `--surface` para el texto (`--muted` 0,62 incluido).

## 8. Verificación realizada en el prototipo

En el runtime del lienzo, con Chromium:
- Escenarios ok, parcial (selección real de `route_parcial._request`: Lun 2 nov · 19:00) y
  hora_invalida (selector de debug).
- Anchos 1440, 1024, 768 y 390 px, sin scroll horizontal.
- `prefers-reduced-motion` y navegación por teclado.
- Sin errores en consola.
