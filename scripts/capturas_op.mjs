/* Capturas de verificación visual del frontend del OP con puntajes (Fase 3b).
 *
 * Requisitos (Playwright ya está instalado como devDependency de frontend/):
 *   1. API real:   .venv/bin/uvicorn api.app:app --port 8000
 *   2. Frontend:   npm --prefix frontend run dev        (proxy /api → :8000)
 *
 * Luego, desde la raíz del repo:
 *     node scripts/capturas_op.mjs        (o BASE=http://localhost:5173 node scripts/capturas_op.mjs)
 *
 * Guarda en reports/capturas/op/ las capturas de: selección con perfil Joven, puntajes
 * personalizados, calculando, resultado ok (milp) y optimizado bajo límite, no incluidas,
 * sin_tiempo, hora_invalida y móvil (390 px).
 *
 * No usa el perfil "por_defecto" sin ajustes: esa petición lee data/precalculo/.
 * Hace ~4 cálculos en vivo (el límite de la API es 30 por hora y por IP).
 */
import { mkdir } from 'node:fs/promises';
import path from 'node:path';

const BASE = process.env.BASE || 'http://localhost:5173';
const SALIDA = path.resolve('reports/capturas/op');
const ESCRITORIO = { width: 1440, height: 900 };
const MOVIL = { width: 390, height: 844 };

async function cargarChromium() {
  try {
    return (await import('playwright')).chromium;
  } catch {
    return (await import('../frontend/node_modules/playwright/index.mjs')).chromium;
  }
}

async function capturar(page, nombre, opciones = {}) {
  const archivo = path.join(SALIDA, `${nombre}.png`);
  await page.screenshot({ path: archivo, ...opciones });
  console.log(`  ✓ ${path.relative(process.cwd(), archivo)}`);
  return archivo;
}

async function abrirPlanificador(page) {
  await page.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  await page.locator('#ro-perfil').waitFor({ timeout: 20000 });
  await page.locator('#planificador').scrollIntoViewIfNeeded();
  await page.evaluate(() => {
    const y = document.getElementById('planificador').getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: y, behavior: 'instant' });
  });
  await page.waitForTimeout(400);
}

async function preparar(page, { dia, hora, perfil }) {
  if (dia) await page.getByRole('button', { name: new RegExp(dia) }).click();
  if (hora) await page.locator('#ro-hora').fill(hora);
  if (perfil) await page.locator('#ro-perfil').selectOption(perfil);
}

/** Fija el puntaje de una atracción por su nombre visible en la lista. */
async function puntaje(page, nombre, valor) {
  const fila = page.locator('li.ro-prow', { hasText: nombre }).first();
  await fila.scrollIntoViewIfNeeded();
  await fila.locator('input.ro-range').fill(String(valor));
}

async function esperarResultado(page) {
  await page.locator('#ro-resultado').waitFor({ timeout: 70000 });
  await page.waitForTimeout(5000); // trazo de la ruta: ~0,15 + 0,9 s por tramo
}

async function main() {
  const chromium = await cargarChromium();
  await mkdir(SALIDA, { recursive: true });
  const navegador = await chromium.launch();
  const capturas = [];

  const ctx = await navegador.newContext({ viewport: ESCRITORIO, locale: 'es-CL' });
  const nueva = async () => {
    const p = await ctx.newPage();
    p.on('console', (m) => {
      if (m.type() === 'error') console.log(`  [consola] ${m.text()}`);
    });
    return p;
  };

  /* 1. Selección con perfil Joven + 2. puntajes personalizados + resultado ok (milp) */
  console.log('→ selección · Joven · 2026-11-03 20:00');
  let page = await nueva();
  await abrirPlanificador(page);
  await preparar(page, { dia: '3 de noviembre', hora: '20:00', perfil: 'joven' });
  await page.locator('.ro-list-panel .ro-panel-body').evaluate((el) => (el.scrollTop = 330));
  await page.waitForTimeout(300);
  capturas.push(await capturar(page, 'seleccion-joven-1440'));

  console.log('→ resultado ok (Joven, 20:00 → milp)');
  await page.getByRole('button', { name: 'Calcular ruta' }).click();
  await esperarResultado(page);
  capturas.push(await capturar(page, 'resultado-ok-1440'));
  await page.locator('#ro-resultado').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  capturas.push(await capturar(page, 'resultado-ok-itinerario-1440'));
  await page.locator('.ro-noinc').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  capturas.push(await capturar(page, 'no-incluidas-1440'));
  await page.close();

  console.log('→ puntajes personalizados (Joven + ajustes)');
  page = await nueva();
  await abrirPlanificador(page);
  await preparar(page, { dia: '3 de noviembre', hora: '14:00', perfil: 'joven' });
  await puntaje(page, 'Big Thunder Mountain', 3);
  await puntaje(page, 'Phantom Manor', 0);
  await puntaje(page, 'Pirates of the Caribbean', 9);
  await puntaje(page, "Peter Pan's Flight", 10);
  await page.locator('.ro-list-panel .ro-panel-body').evaluate((el) => (el.scrollTop = 240));
  await page.waitForTimeout(300);
  capturas.push(await capturar(page, 'puntajes-personalizados-1440'));

  /* 3. Calculando (horizonte largo, puntajes personalizados: cálculo en vivo > 3 s) */
  console.log('→ calculando (14:00, personalizado)');
  await page.getByRole('button', { name: 'Calcular ruta' }).click();
  await page.locator('.ro-calc-sub').waitFor({ timeout: 10000 }).catch(() => {
    console.log('  (el cálculo terminó antes de 3 s: sin texto de paciencia)');
  });
  await page.waitForTimeout(800);
  capturas.push(await capturar(page, 'calculando-1440'));
  await esperarResultado(page);
  const metodo = await page.locator('.ro-metodo').textContent();
  console.log(`  método: ${metodo}`);
  capturas.push(await capturar(page, 'resultado-personalizado-1440'));
  await page.close();

  /* 4. sin_tiempo: Grupo familiar, 2026-11-02 20:59 (1 min disponible) */
  console.log('→ sin_tiempo');
  page = await nueva();
  await abrirPlanificador(page);
  await preparar(page, { dia: '2 de noviembre', hora: '20:59', perfil: 'grupo_familiar' });
  await page.getByRole('button', { name: 'Calcular ruta' }).click();
  await page.locator('#ro-resultado .ro-alert').waitFor({ timeout: 30000 });
  await page.waitForTimeout(600);
  capturas.push(await capturar(page, 'sin-tiempo-1440'));
  await page.close();

  /* 5. hora_invalida: 05:00 */
  console.log('→ hora_invalida');
  page = await nueva();
  await abrirPlanificador(page);
  await preparar(page, { dia: '1 de noviembre', hora: '05:00', perfil: 'joven' });
  await page.waitForTimeout(300);
  capturas.push(await capturar(page, 'hora-invalida-1440'));
  await page.close();
  await ctx.close();

  /* 6. Móvil 390×844 */
  console.log('→ móvil 390×844');
  const ctxMovil = await navegador.newContext({
    viewport: MOVIL,
    locale: 'es-CL',
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 2,
  });
  const movil = await ctxMovil.newPage();
  await abrirPlanificador(movil);
  await preparar(movil, { dia: '3 de noviembre', hora: '20:00', perfil: 'joven' });
  await movil.getByRole('button', { name: /Fantasyland/ }).click();
  await puntaje(movil, "Peter Pan's Flight", 10);
  await movil.waitForTimeout(300);
  capturas.push(await capturar(movil, 'movil-390-seleccion'));
  await movil.getByRole('button', { name: 'Calcular ruta' }).click();
  await esperarResultado(movil);
  capturas.push(await capturar(movil, 'movil-390-mapa'));
  await movil.locator('#ro-resultado').scrollIntoViewIfNeeded();
  await movil.waitForTimeout(300);
  capturas.push(await capturar(movil, 'movil-390-itinerario'));
  await ctxMovil.close();

  await navegador.close();
  console.log(`\n${capturas.length} capturas en ${path.relative(process.cwd(), SALIDA)}/`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
