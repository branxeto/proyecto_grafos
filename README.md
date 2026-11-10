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

En producción el frontend llama a `/api/*` en el mismo origen: el servidor web debe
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
