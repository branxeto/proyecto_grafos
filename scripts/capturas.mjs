/* Capturas de verificación visual del frontend (Fase 4).
 *
 * Requisitos:
 *   1. El navegador de Playwright (NO está instalado en este equipo; es lo único que falta
 *      para que este script corra):   cd frontend && npx playwright install chromium
 *      Si faltan librerías del sistema:  npx playwright install --with-deps chromium
 *   2. El servidor de Vite con mocks:  cd frontend && npm run dev:mocks
 *
 * Luego, desde la raíz del repo:
 *     node scripts/capturas.mjs            (o BASE=http://localhost:5173 node scripts/capturas.mjs)
 *
 * Guarda en reports/capturas/:
 *   hero-1440.png · planificador-1440.png · resultado-ok-1440.png ·
 *   resultado-parcial-1440.png · movil-390-{hero,planificador,resultado}.png
 */
import { mkdir } from 'node:fs/promises';
import path from 'node:path';

const BASE = process.env.BASE || 'http://localhost:5173';
const SALIDA = path.resolve('reports/capturas');
const ESCRITORIO = { width: 1440, height: 900 };
const MOVIL = { width: 390, height: 844 };

/** Marca atracciones por su nombre visible en la lista (más estable que por id). */
async function marcarPorNombre(page, nombres) {
  for (const nombre of nombres) {
    const fila = page.locator('label.ro-row', { hasText: nombre }).first();
    await fila.scrollIntoViewIfNeeded();
    await fila.locator('input.ro-check').check();
  }
}

async function calcular(page) {
  await page.getByRole('button', { name: 'Calcular ruta' }).click();
  await page.locator('#ro-resultado').waitFor({ timeout: 20000 });
  // El trazo de la ruta dura ~0,15 + 0,9 s por tramo; se espera a que termine.
  await page.waitForTimeout(5000);
}

async function capturar(page, nombre) {
  const archivo = path.join(SALIDA, `${nombre}.png`);
  await page.screenshot({ path: archivo });
  console.log(`  ✓ ${path.relative(process.cwd(), archivo)}`);
  return archivo;
}

/* playwright está instalado como devDependency de frontend/. */
async function cargarChromium() {
  try {
    return (await import('playwright')).chromium;
  } catch {
    return (await import('../frontend/node_modules/playwright/index.mjs')).chromium;
  }
}

async function main() {
  const chromium = await cargarChromium();
  await mkdir(SALIDA, { recursive: true });
  const navegador = await chromium.launch();
  const capturas = [];

  /* ---------- Escritorio 1440×900 ---------- */
  const ctx = await navegador.newContext({ viewport: ESCRITORIO, locale: 'es-CL' });
  const page = await ctx.newPage();
  page.on('console', (m) => {
    if (m.type() === 'error') console.log(`  [consola] ${m.text()}`);
  });

  console.log(`→ ${BASE}/ (hero)`);
  await page.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  await page.locator('.ro-ui.is-on').waitFor({ timeout: 15000 });
  capturas.push(await capturar(page, 'hero-1440'));

  console.log('→ planificador');
  await page.locator('#planificador').scrollIntoViewIfNeeded();
  await page.locator('.ro-mapbox').waitFor();
  await page.waitForTimeout(600);
  capturas.push(await capturar(page, 'planificador-1440'));

  console.log('→ resultado ok (4 atracciones de zonas distintas)');
  await marcarPorNombre(page, [
    'Horse-Drawn Streetcars',
    'Big Thunder Mountain',
    'Pirates of the Caribbean',
    '"it\'s a small world"',
  ]);
  await calcular(page);
  await page.locator('#ro-resultado').scrollIntoViewIfNeeded();
  capturas.push(await capturar(page, 'resultado-ok-1440'));

  console.log('→ resultado parcial (escenario de ?debug=1)');
  const paginaDebug = await ctx.newPage();
  await paginaDebug.goto(`${BASE}/?debug=1`, { waitUntil: 'networkidle' });
  await paginaDebug.locator('#planificador').scrollIntoViewIfNeeded();
  await paginaDebug.getByRole('button', { name: 'parcial', exact: true }).click();
  await marcarPorNombre(paginaDebug, ['Horse-Drawn Streetcars', 'Big Thunder Mountain']);
  await calcular(paginaDebug);
  await paginaDebug.locator('#ro-resultado').scrollIntoViewIfNeeded();
  capturas.push(await capturar(paginaDebug, 'resultado-parcial-1440'));
  await paginaDebug.close();
  await ctx.close();

  /* ---------- Móvil 390×844 ---------- */
  console.log('→ flujo móvil 390×844');
  const ctxMovil = await navegador.newContext({
    viewport: MOVIL,
    locale: 'es-CL',
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 2,
  });
  const movil = await ctxMovil.newPage();
  await movil.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  await movil.locator('.ro-ui.is-on').waitFor({ timeout: 15000 });
  capturas.push(await capturar(movil, 'movil-390-hero'));
  await movil.locator('#planificador').scrollIntoViewIfNeeded();
  await movil.waitForTimeout(600);
  capturas.push(await capturar(movil, 'movil-390-planificador'));
  await movil.getByRole('button', { name: /Fantasyland/ }).click();
  await marcarPorNombre(movil, ['"it\'s a small world"', "Peter Pan's Flight"]);
  await calcular(movil);
  await movil.locator('#ro-resultado').scrollIntoViewIfNeeded();
  capturas.push(await capturar(movil, 'movil-390-resultado'));
  await ctxMovil.close();

  await navegador.close();
  console.log(`\n${capturas.length} capturas en ${path.relative(process.cwd(), SALIDA)}/`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
