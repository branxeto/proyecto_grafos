# Ruta Óptima — Disneyland Park París

Orienteering Problem (OP) formulado como MILP (SciPy `milp` / HiGHS, subtours MTZ,
caminatas precalculadas con Dijkstra) sobre el grafo peatonal del parque, con una API
FastAPI y una landing page React que calcula el recorrido óptimo.

## Demo local

### Requisitos

- Docker + Docker Compose (PostgreSQL 16 en el contenedor `postgres_grafos`).
- Python 3.10 con el entorno `.venv/` (`requirements-dev.txt`: runtime de `requirements.txt` + uvicorn, pytest, httpx).
- Node.js 20+ (probado con 24) y npm.
- Puerto 5432 libre: el PostgreSQL 14 nativo debe seguir **deshabilitado**.

### 1. Base de datos

```bash
docker compose up -d          # crea parque_atracciones desde db/01..03 la primera vez
psql -X -P pager=off -At -h localhost -U usuario -d parque_atracciones -c "SELECT version();"
# → debe responder PostgreSQL 16.x
```

Credenciales: `usuario` / `usuario`, BD `parque_atracciones`, puerto 5432 (se pueden
cambiar con `PG_HOST`, `PG_PORT`, `PG_DBNAME`, `PG_USER`, `PG_PASSWORD`).
No usar `docker compose down -v` sin respaldo del seed: borra el volumen.

### 2. API (FastAPI)

```bash
python3 -m venv .venv               # solo la primera vez
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn api.app:app --port 8000
```

### 3. Frontend (React + Vite + TS)

```bash
npm --prefix frontend install       # solo la primera vez
npm --prefix frontend run dev       # API real vía proxy /api → :8000
npm --prefix frontend run dev:mocks # sin API ni BD (JSON de frontend/public/assets)
```

Build de producción (`frontend/.env.production` fija `VITE_USE_MOCKS=false`):

```bash
npm --prefix frontend run build     # genera frontend/dist/
npm --prefix frontend run preview
```

En producción el frontend llama a `/api/*` en el mismo origen (ver "Despliegue"): el servidor web debe
redirigir `/api` a uvicorn. La petición a `/api/route` no tiene timeout en el cliente;
el proxy tampoco debería cortarla antes de 60 s.

### URLs

| Servicio            | URL                                   |
|---------------------|---------------------------------------|
| Frontend (dev)      | http://localhost:5173                 |
| Frontend (mocks, escenarios) | http://localhost:5173/?debug=1 |
| API                 | http://localhost:8000/api/health      |
| Datos del parque    | GET http://localhost:8000/api/park    |
| Cálculo de ruta     | POST http://localhost:8000/api/route  |
| Documentación API   | http://localhost:8000/docs            |

### Tests

```bash
.venv/bin/python -m pytest -q        # requiere la BD arriba (regresión, planificador, API)
npm --prefix frontend run build      # tsc -b + vite build, sin errores de TypeScript
```

## Estructura

- `main.py` — modelo original (script). `api/optimizador.py` — mismo modelo, invocable.
- `api/planificador.py` — regla de descarte por prefijos (preprocesamiento; no altera el MILP).
- `api/app.py` — endpoints FastAPI. `api/datos.py`, `api/config.py` — acceso a BD y constantes.
- `frontend/` — landing page. `tests/` — pytest. `db/` — init + seed de Postgres.
- `data/osm/` — coordenadas OSM de referencia (ODbL).

## Despliegue

Producción: **https://ruta-optima-udp.vercel.app** (dominio del proyecto Vercel
`ruta-optima`; también responde en https://ruta-optima-teal.vercel.app). Ambos apuntan
siempre al último deploy `--prod`.

### Arquitectura

```
navegador ──HTTPS──▶ Vercel (un proyecto, región gru1 · São Paulo)
                      ├─ /api/*  → servicio "api": función Python 3.12, FastAPI api.app:app
                      │             (maxDuration 60 s, ~197 MB con numpy/scipy)
                      │             └─ psycopg2 ──TLS──▶ Supabase Transaction pooler :6543
                      │                                  PostgreSQL 17 · sa-east-1 · rol ruta_api
                      └─ /*      → servicio "web": estáticos de Vite (frontend/dist)
```

- `vercel.json` usa **Vercel Services** (beta): `web` (root `frontend/`, `npm ci` +
  `npm run build`, salida `dist`) y `api` (root `./`, framework `fastapi`, entrypoint
  `api.app:app`). Las rewrites `/api/(.*)` → `api` y `/(.*)` → `web` dejan todo en el mismo
  dominio, sin CORS. El servicio recibe la ruta original (`/api/route`).
- Solo `api/app.py` se convierte en función: el entrypoint explícito evita que Vercel tome
  `main.py`, y con Services la carpeta `api/` no genera funciones por archivo.
  `excludeFiles` deja fuera tests, diseño, datos, scripts, `db/`, `frontend/` y archivos
  ocultos (`.env*`).
- `requirements.txt` tiene solo las dependencias de runtime; `.python-version` fija 3.12.
- Cron diario (`crons` en la raíz de `vercel.json`): `GET /api/health` a las 12:00 UTC
  (en Hobby, ±59 min). Ese endpoint consulta la BD, así Supabase free no se pausa por
  inactividad.

### Variables

| Dónde | Variable | Contenido |
|---|---|---|
| Vercel (Production y Preview, *Sensitive*) | `DATABASE_URL` | URL del Transaction pooler con el rol `ruta_api` |
| `.env.supabase` (local, ignorado por git) | `SUPABASE_SESSION_URL` | Session pooler, rol `postgres` (carga y administración) |
| | `SUPABASE_TRANSACTION_URL` | Transaction pooler, rol `postgres` |
| | `RUTA_API_TRANSACTION_URL` | Transaction pooler, rol `ruta_api` (la que usa Vercel) |

`api/config.py` usa `DATABASE_URL` si existe (con `sslmode=require` si la URL no lo trae).
Sin ella, usa `PG_*` y el contenedor local, como siempre.
La cadena de `ruta_api` tiene la forma
`postgresql://ruta_api.<project_ref>:<contraseña>@<host-pooler>:6543/postgres`.

### Seguridad de la BD

- RLS activado en las 3 tablas (sin `FORCE`). Con la Data API de Supabase deshabilitada,
  solo se accede por conexión directa.
- `ruta_api` no es superusuario, no tiene `CREATEROLE`, `CREATEDB` ni `BYPASSRLS`.
  Tiene `USAGE` en `public`, `SELECT` en las 3 tablas y la política
  `lectura_api … FOR SELECT TO ruta_api USING (true)` en cada una. Los `INSERT` fallan.

### Diferencias con la BD local

- Versión: Supabase usa PostgreSQL **17.11**; el contenedor local, **16.13**. Las rutas
  (`/api/route`) dan el mismo resultado en ambos.
- `extra_float_digits`: Supabase lo trae en `0` (15 dígitos) y el local en `1` (salida
  exacta). `ALTER ROLE ruta_api SET extra_float_digits = 1` (lo aplica el script de carga)
  hace que las coordenadas de `/api/park` coincidan. Las conexiones del pooler abiertas
  antes del cambio conservan el valor viejo hasta que se reciclan.
- Orden de nodos en `/api/park`: el `ORDER BY nombre` depende de la collation de cada
  servidor (`en_US.UTF-8` con distinta versión de librería), así que en Supabase
  `"it's a small world"` sale primero. La interfaz no lo nota porque el frontend reordena
  con `localeCompare('es')`.

### Comandos

No hay integración con GitHub: los deploys se hacen **a mano con la CLI** (build remoto,
nunca `--prebuilt`).

```bash
vercel link --project ruta-optima   # solo la primera vez en una copia nueva del repo
vercel deploy                       # preview (protegido por Vercel Authentication)
vercel deploy --prod                # producción → https://ruta-optima-udp.vercel.app
vercel curl /api/health --deployment <url-del-preview>   # probar un preview protegido
```

Build local para revisar la función (necesita `uv` y Python 3.12, por ejemplo
`.venv/bin/pip install uv && .venv/bin/uv python install 3.12`):

```bash
PATH="$HOME/.local/bin:$PWD/.venv/bin:$PATH" VERCEL_ANALYZE_BUILD_OUTPUT=1 vercel build --yes
rm -rf .vercel/output    # no reutilizar ese build para desplegar
```

Variables de entorno (el valor se lee de `.env.supabase` por stdin, sin mostrarlo):

```bash
set -a; source .env.supabase; set +a
printf %s "$RUTA_API_TRANSACTION_URL" | vercel env add DATABASE_URL production --sensitive --force
printf %s "$RUTA_API_TRANSACTION_URL" | vercel env add DATABASE_URL preview --sensitive --force
```

### Recargar Supabase

```bash
scripts/supabase_cargar.sh           # aborta si las tablas ya existen
scripts/supabase_cargar.sh --reset   # DROP de las 3 tablas y carga desde cero
```

El script aplica `db/01..03` transformados en vuelo, sin modificar los archivos: 01+02 en
una transacción y 03 en otra sesión, exigiendo el NOTICE `03: OK`. Después configura RLS
y `ruta_api`: reutiliza la contraseña de `RUTA_API_TRANSACTION_URL` o, si no existe, la
genera y la añade a `.env.supabase`. Al final verifica `38|150|188` y `37|39`, como
`postgres` y como `ruta_api` por el Transaction pooler. Nunca imprime URLs ni contraseñas.
No lo ejecutes con `bash -x`.
