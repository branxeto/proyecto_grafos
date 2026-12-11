# Proyecto Grafos y Algoritmos — Optimización de rutas (Disneyland Park París)

## Contexto
- Orienteering Problem (OP) formulado como MILP en `main.py` (SciPy `milp` / HiGHS),
  con eliminación de subtours MTZ y `d_walk` precalculado con Dijkstra (networkx).
- Grafo peatonal: 37 nodos y 39 aristas (38 de conexiones_manuales en scrapper.cpp,
  corregidas por db/03-correccion-conexiones.sql). Entrada: Disneyland Railroad Main Street
  Station, id `0d9296c0-a76c-4578-b0f9-2ff4b4e385b5`.
- BD: PostgreSQL 16 en Docker (contenedor `postgres_grafos`, usuario/usuario,
  BD `parque_atracciones`, puerto 5432).
- Objetivo actual: landing page demo (frontend + API) sobre estos datos.

## Invariantes (NO romper)
1. `api/optimizador.py` (`resolver_op` = F0 con P_i = 1) es la referencia y no se modifica;
   las variantes y los puntajes P_i viven en `api/formulaciones.py` y se validan contra
   fuerza bruta (Held-Karp). El modelo NO tiene arco Entrada→FIN_VIRTUAL: el caso
   "nada cabe" se detecta antes del solver (`sin_tiempo`). `main.py` y
   `tests/_main_original.py` tampoco se modifican (referencia histórica).
2. Los scrapers se ejecutan UNA sola vez. `scrapper` no tiene ON CONFLICT en conexiones
   (duplicaría filas) y `scrapper_time_wait` aborta por UNIQUE(atraccion_id, dia).
   Antes de ejecutarlos, las 3 tablas deben tener count = 0.
3. Después de generar `db/02-seed.sql`, la única fuente de datos es el seed.
   No volver a consultar api.themeparks.wiki.
4. Nunca ejecutar `docker compose down -v` sin un respaldo verificado del seed fuera del repo.
5. No hacer `git push`. Los commits van solo en la rama `feature/op-libre`
   (`feature/landing` queda como base, igual que la versión desplegada).

## Entorno local (Ubuntu 22.04 en WSL 2)
- libcurl 7.81 no define CURL_WRITEFUNC_ERROR: compilar SIEMPRE con -DCURL_WRITEFUNC_ERROR=0.
- libpqxx 6.4 (la de 22.04) compila el código sin cambios.
- Hay un PostgreSQL 14 nativo instalado y DESHABILITADO en systemd. Nunca iniciarlo ni
  habilitarlo: compite por 127.0.0.1:5432 con el contenedor. Si hay errores de conexión,
  detenerse e informar; no intentar "arreglarlo" iniciando servicios.
- Las credenciales de psql están en ~/.pgpass. Usar siempre:
  `psql -X -P pager=off -h localhost -U usuario -d parque_atracciones -c "<SQL>"`
  (sin PGPASSWORD=… delante: rompe la coincidencia con las reglas de permisos).
- Verificar el servidor con `psql -X -P pager=off -At -h localhost -U usuario -d parque_atracciones -c "SELECT version();"`
  → debe ser 16.x. Si es 14.x, DETENERSE.
- Los binarios ya están compilados en build/ (scrapper, scrapper_time_wait).

## Estructura
- `db/01-init.sql`, `db/02-seed.sql`, `db/03-correccion-conexiones.sql`: inicialización
  de Postgres (orden alfabético).
- `data/osm/disneyland_park.geojson`: coordenadas OSM de referencia (ODbL).
- `scripts/`: scripts auxiliares de verificación. `precalcular_op.py` genera
  `data/precalculo/` (reanudable, `--workers`); `capturas_op.mjs` toma las capturas de
  Playwright del frontend del OP en `reports/capturas/op/` (`capturas.mjs` es del flujo viejo).
- `data/precalculo/`: `op_por_defecto_<fecha>.json` = {"resultados": {"HH:MM": respuesta}}
  del perfil "por_defecto" cada 5 min (F0 sin límite). Lo genera el script; no editar a mano.
- `data/mock/op/`: mocks del contrato de la Fase 3a (`route_ok_precalculado`, `route_ok_vivo`,
  `route_sin_tiempo`, `route_hora_invalida`, `perfiles`), con `_request`. Los usa el
  frontend con `VITE_USE_MOCKS=true`. `data/mock/route_*.json` (contrato viejo) solo los
  usan los tests de la regla de prefijos.
- `reports/`: reportes de verificación. `logs/`: salidas de scrapers.
- `build/`: binarios compilados (ignorado por git).
- `api/`: backend FastAPI.
  - `optimizador.py`: el modelo de `main.py` hecho invocable (formulación idéntica).
  - `formulaciones.py`: EXPERIMENTO F0–F3 con puntajes P_i ∈ [0,10] (`resolver_op_variante`).
    `time_limit` (opcional) lo usan `planificar_op` y `scripts/experimento_formulaciones.py`.
  - `planificador.py`: `planificar_op` es el FLUJO DE PRODUCCIÓN: candidatas ∩ {P > 0},
    detección previa de `sin_candidatas`/`sin_tiempo`, F0 de `formulaciones.py` con
    `time_limit` y respaldo voraz; `brecha_puntos` desde la cota dual. La regla de descarte
    por prefijos (`planificar`, cotas y certificado UB) queda solo como historial (tests).
  - `perfiles.py`: `CATEGORIAS` (32 candidatas: infantil/familiar/adrenalina) y `PERFILES`
    (por_defecto, nino_adolescente, joven, grupo_familiar, grupo_amigos → puntaje por
    categoría); `combinar(perfil, puntajes)` valida enteros 0–10 e ids candidatos.
  - `heuristica.py`: `voraz_razon` (máx P_j/t_ij que aún cabe), respaldo sin solución.
  - `candidatas.py`: `tipo_nodo` y candidatas por fecha (fuera estaciones y sin dato de espera).
  - `app.py` (GET /api/health, GET /api/park, GET /api/perfiles, POST /api/route),
    `datos.py`, `config.py` (`OP_TIME_LIMIT_S`: límite de HiGHS en s para cálculos en vivo,
    por defecto 20).
- `frontend/`: React + Vite + TS. `src/lib/api.ts` es el único acceso a datos
  (`VITE_USE_MOCKS=true` usa `public/assets/park.json` y `data/mock/op/*.json`).
  `.env.production` fija mocks=false. Timeout de fetch y del proxy de Vite: 60 s.
- `tests/`: `test_regresion.py` (salida idéntica a `main.py`, vía `_main_original.py`),
  `test_planificador.py`, `test_planificador_op.py`, `test_api.py`. Requieren la BD arriba.

## Contrato de la API (Fase 3a)
- `GET /api/perfiles` → `{perfiles: [{id, nombre}], categorias: {id: categoría},
  puntajes: {perfil: {id: 0–10}}}`.
- `POST /api/route` ← `{fecha, hora_inicio, perfil?, puntajes?}` (`puntajes` = {id: entero
  0–10} que sobrescribe al perfil; `seleccion` → 422; ids o valores inválidos → 422).
  → `estado` ok | hora_invalida | sin_tiempo | sin_candidatas; `metodo` precalculado | milp |
  milp_limite | voraz (null si no hay ruta); `optimo_verificado`; `brecha_puntos`;
  `puntaje_total`, `n_candidatas`, `n_visitadas`, `t_max_min`, `tiempo_total_min`,
  `itinerario` (con `puntaje`), `tramos`, `no_incluidas` [{id, nombre, puntaje}],
  `excluidas` [{id, nombre, motivo: estacion | sin_dato_espera | puntaje_cero}], `mensaje`.
- Orden: (1) "por_defecto" sin `puntajes` → precálculo, con la hora redondeada HACIA ARRIBA
  al múltiplo de 5 (indicado en `mensaje`); (2) caché LRU (256) por puntajes efectivos;
  (3) cálculo en vivo con `OP_TIME_LIMIT_S` y límite por IP (1 concurrente, 30/h → 429).

## Comandos
- API: `.venv/bin/uvicorn api.app:app --port 8000`
- Frontend: `npm --prefix frontend run dev` (proxy /api → :8000) · `run dev:mocks` · `run build`
- Tests: `.venv/bin/python -m pytest -q` (`-m "not perf"` omite las lentas) y `npm --prefix frontend run build` (sin errores TS).

## Convenciones
- Idioma: español (código, comentarios, commits).
- Python: entorno en `.venv/`; ejecutar con `.venv/bin/python`; dependencias de runtime en
  `requirements.txt` (las instala Vercel) y de desarrollo en `requirements-dev.txt`
  (`.venv/bin/pip install -r requirements-dev.txt`).
- Compilación C++: `g++ -std=c++17 -O2 -DCURL_WRITEFUNC_ERROR=0 $(pkg-config --cflags libpqxx libcurl) <src> -o build/<bin> $(pkg-config --libs libpqxx libcurl) -lpq`
