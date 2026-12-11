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
- `scripts/`: scripts auxiliares de verificación.
- `reports/`: reportes de verificación. `logs/`: salidas de scrapers.
- `build/`: binarios compilados (ignorado por git).
- `api/`: backend FastAPI.
  - `optimizador.py`: el modelo de `main.py` hecho invocable (formulación idéntica).
  - `formulaciones.py`: EXPERIMENTO F0–F3 con puntajes P_i ∈ [0,10] (`resolver_op_variante`).
    `time_limit` existe solo aquí (opcional) y en `scripts/experimento_formulaciones.py`.
  - `planificador.py`: regla de descarte por prefijos, cotas y certificado UB. Es
    PREPROCESAMIENTO alrededor del MILP: elige el prefijo S[:k*] que cabe y llama al modelo
    tal cual; no cambia objetivo ni restricciones.
  - `app.py` (GET /api/health, GET /api/park, POST /api/route), `datos.py`, `config.py`.
- `frontend/`: React + Vite + TS. `src/lib/api.ts` es el único acceso a datos
  (`VITE_USE_MOCKS=true` usa los JSON de `public/assets`). `.env.production` fija mocks=false.
- `tests/`: `test_regresion.py` (salida idéntica a `main.py`, vía `_main_original.py`),
  `test_planificador.py`, `test_api.py`. Requieren la BD arriba.

## Comandos
- API: `.venv/bin/uvicorn api.app:app --port 8000`
- Frontend: `npm --prefix frontend run dev` (proxy /api → :8000) · `run dev:mocks` · `run build`
- Tests: `.venv/bin/python -m pytest -q` y `npm --prefix frontend run build` (sin errores TS).

## Convenciones
- Idioma: español (código, comentarios, commits).
- Python: entorno en `.venv/`; ejecutar con `.venv/bin/python`; dependencias de runtime en
  `requirements.txt` (las instala Vercel) y de desarrollo en `requirements-dev.txt`
  (`.venv/bin/pip install -r requirements-dev.txt`).
- Compilación C++: `g++ -std=c++17 -O2 -DCURL_WRITEFUNC_ERROR=0 $(pkg-config --cflags libpqxx libcurl) <src> -o build/<bin> $(pkg-config --libs libpqxx libcurl) -lpq`
