# Ruta Óptima — Optimización de rutas en Disneyland Park (Paris)

Proyecto semestral de **Grafos y Algoritmos** (Universidad Diego Portales, 2026-2).
Integrantes: Joaquín Silva, Branco Burotto, Benjamín Pérez, Vicente Lagos · Profesor: Karol Suchan.

*Ruta Óptima* es una aplicación web que calcula el recorrido de un visitante por Disneyland Park.
El visitante indica la fecha, la hora de inicio y su interés en cada atracción (puntaje de 0 a 10).
Con esos datos, el sistema resuelve un **Orienteering Problem (OP)** formulado como un MILP y decide
**qué atracciones visitar y en qué orden**, maximizando el puntaje acumulado sin superar el tiempo
disponible `T_max = hora de cierre − hora de inicio`.

---

## 1. Acceso al software desplegado

| | |
|---|---|
| **Aplicación web** | https://ruta-optima-udp.vercel.app |
| **Repositorio (público)** | https://github.com/branxeto/proyecto_grafos |
| **Código de esta entrega en GitHub** | https://github.com/branxeto/proyecto_grafos/tree/entrega-final |
| **Rama desplegada** | `feature/op-libre` |
| **Commit desplegado** | `a0cd71b` |
| **Etiqueta de la entrega** | `entrega-final` |
| **Infraestructura** | Vercel (frontend y función Python) y PostgreSQL administrado en Supabase |

No se necesita cuenta ni instalación: basta abrir la URL en un navegador de escritorio o móvil.
La primera solicitud puede tardar unos segundos más por el arranque en frío de la función serverless.

### Correspondencia entre el código y el despliegue
La versión desplegada en la web corresponde al commit `a0cd71b` de la rama `feature/op-libre`,
marcado con la etiqueta `entrega-final`. Para obtener exactamente ese código:

```bash
git clone https://github.com/branxeto/proyecto_grafos.git
cd proyecto_grafos
git checkout entrega-final
git rev-parse --short HEAD      # a0cd71b
```

> La rama `main` contiene versiones previas e integraciones del equipo. El código de la aplicación
> desplegada está en `feature/op-libre` / `entrega-final`.

---

## 2. Modo de uso de la aplicación web

1. **Abrir la aplicación** y pulsar el botón de la portada para ir a *Arma tu recorrido*.
2. **Elegir la fecha de visita.** Hay cinco fechas con datos históricos de espera (1–5 de noviembre de 2026).
   El horario es 09:30–22:00 el 1 de noviembre y 09:30–21:00 del 2 al 5 de noviembre.
3. **Elegir la hora de inicio.** La aplicación muestra el tiempo disponible (`T_max`). El punto de partida
   es fijo: la estación *Disneyland Railroad Main Street Station*, junto a la entrada.
4. **Asignar puntajes.** Un perfil (*Por defecto, Niño/adolescente, Joven, Grupo familiar, Grupo de amigos*)
   precarga un puntaje entre 0 y 10 para cada atracción, y cada puntaje se puede ajustar con su control
   deslizante.
   - `0` = sin interés: la atracción se excluye. También sirve para expresar restricciones de estatura,
     edad o intensidad.
   - `1–10` = interés creciente.
   - Al modificar un puntaje, el perfil pasa a *Personalizado*. *Restablecer perfil* recupera los valores
     originales.
5. **Pulsar *Calcular ruta*.** El resultado se presenta así:
   - **Mapa:** atracciones visitadas en turquesa, numeradas según el orden óptimo y unidas por flechas que
     indican la secuencia. Las atracciones con puntaje positivo que no entran en la ruta aparecen con
     contorno discontinuo.
   - **Itinerario:** hora de llegada, espera, subida, duración y tiempo acumulado de cada atracción.
   - **Resumen:** puntaje total, tiempo usado / disponible, hora de término y etiqueta de calidad
     (*Ruta óptima verificada*, *brecha ≤ X puntos* o *solución heurística*).
6. **Editar preferencias** permite cambiar fecha, hora o puntajes y recalcular.

**Casos de prueba sugeridos para la revisión:**

| Caso | Fecha | Hora | Perfil | Qué se observa |
|---|---|---|---|---|
| A | 1 nov | 09:30 | Por defecto | Respuesta precalculada (~0,5 s); caben casi todas las atracciones |
| B | 1 nov | 15:45 | Joven | Cálculo en vivo; aparecen atracciones *no incluidas* |
| C | 1 nov | 05:45 | — | Hora inválida: el botón de cálculo se deshabilita |

---

## 3. Cómo se calcula la ruta (resumen)

1. **Grafo peatonal** (37 nodos, 39 aristas) → tiempos mínimos de caminata entre todo par de ubicaciones
   con **Dijkstra** (`networkx`).
2. **Candidatas** `A`: atracciones con dato de espera en la fecha y puntaje > 0. Se excluyen las estaciones
   del tren, por lo que quedan 32 candidatas el 1 de noviembre y 31 del 2 al 5.
3. **MILP del OP** resuelto con `scipy.optimize.milp` (HiGHS, Branch-and-Cut). Elimina subtours con MTZ y
   usa el desempate lexicográfico `ε = 1/(2·T_max)`: primero maximiza el puntaje y, a igual puntaje,
   minimiza el tiempo.
4. **Producción:**
   - El perfil *Por defecto* está **precalculado** (702 instancias, cada 5 min).
   - El resto se resuelve **en vivo** con un límite de **20 s**.
   - Si se alcanza el límite, se entrega la mejor ruta con una **brecha certificada** en puntos. Si no hay
     solución factible, se entrega una ruta **heurística voraz** identificada como tal.

La formulación completa está en la sección 5.4 del informe y la arquitectura en la sección 5.2.

---

## 4. Estructura del código fuente

| Ruta | Contenido |
|---|---|
| `api/` | Backend FastAPI desplegado en Vercel: endpoints, flujo de cálculo, formulación MILP del OP con puntajes, perfiles de visita y heurística de respaldo |
| `frontend/` | Aplicación React + Vite (TypeScript): panel de preferencias, mapa ilustrado y resultado |
| `db/` | Esquema y datos de PostgreSQL (se cargan automáticamente al crear el contenedor) |
| `data/precalculo/` | Rutas precalculadas del perfil *Por defecto* |
| `scrapper.cpp`, `scrapper_time_wait.cpp` | Extractores en C++ (libcurl + nlohmann/json + libpqxx) contra la API de themeparks.wiki |
| `main.py` | Implementación de referencia del modelo descrita en la sección 6.2 del informe |
| `scripts/` | Precálculo, benchmark y experimentos de formulaciones |
| `tests/` | Pruebas automatizadas (`pytest`), incluida la validación contra fuerza bruta (Held-Karp) |
| `vercel.json` | Configuración del despliegue |

> **Nota sobre los datos:** la base incluida en `db/` contiene los registros de espera del 1 al 5 de
> noviembre de 2026, que son los que usa la aplicación web. Los registros de la instancia de evaluación
> de la sección 6 del informe no forman parte del repositorio, por lo que `main.py` se ejecuta sobre las
> fechas incluidas.

---

## 5. Ejecución local (opcional)

**Requisitos:** Docker con Docker Compose, Python 3.10 o superior (el despliegue usa 3.12),
Node.js 20 o superior y npm. El puerto 5432 debe estar libre.

```bash
# 1) Obtener el código entregado
git clone https://github.com/branxeto/proyecto_grafos.git
cd proyecto_grafos
git checkout entrega-final

# 2) Base de datos: crea el contenedor de PostgreSQL y carga db/ automáticamente la primera vez
docker compose up -d

# 3) Backend (API en http://localhost:8000; documentación interactiva en /docs)
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt     # dependencias de ejecución + uvicorn y pytest
.venv/bin/uvicorn api.app:app --port 8000

# 4) Frontend, en otra terminal (http://localhost:5173; redirige /api al puerto 8000)
npm --prefix frontend install
npm --prefix frontend run dev
```

Sin configuración adicional, la API se conecta al contenedor local con los valores definidos en
`docker-compose.yml`. Para usar otra base de datos, defina `DATABASE_URL` o las variables `PG_HOST`,
`PG_PORT`, `PG_DBNAME`, `PG_USER` y `PG_PASSWORD` en el entorno. **No versione credenciales**: si las
guarda en un archivo `.env`, ese archivo debe estar en `.gitignore`.

Para revisar solo la interfaz, sin base de datos ni API, existe un modo con datos de ejemplo:
`npm --prefix frontend run dev:mocks`.

**Pruebas** (requieren la base de datos en ejecución):
```bash
.venv/bin/python -m pytest -q -m "not perf"   # excluye las pruebas de rendimiento
npm --prefix frontend run build               # compila el frontend y verifica los tipos de TypeScript
```

**Extractores (opcional; los datos ya están en `db/`):**
```bash
g++ -std=c++17 -DCURL_WRITEFUNC_ERROR=0 scrapper.cpp -o scrapper -lcurl -lpqxx -lpq
```

---

## 6. API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/health` | Estado del servicio |
| `GET` | `/api/park` | Nodos, aristas, fechas y horarios del parque |
| `GET` | `/api/perfiles` | Perfiles de visita y sus puntajes por atracción |
| `POST` | `/api/route` | Calcula la ruta óptima |

```bash
curl -s -X POST https://ruta-optima-udp.vercel.app/api/route \
  -H "Content-Type: application/json" \
  -d '{"fecha":"2026-11-01","hora_inicio":"15:45","perfil":"joven"}'
```

El cuerpo acepta `perfil` (`por_defecto`, `nino_adolescente`, `joven`, `grupo_familiar`, `grupo_amigos`)
y/o `puntajes` (`{id_atraccion: entero 0–10}`); si llegan ambos, prevalecen los puntajes.

La respuesta incluye:
- `estado`: `ok`, `hora_invalida`, `sin_candidatas` o `sin_tiempo`.
- `metodo`: `precalculado`, `milp`, `milp_limite` o `voraz`.
- Datos de la ruta: `puntaje_total`, `t_max_min`, `tiempo_total_min`, `itinerario`, `no_incluidas` y
  `excluidas` (con su motivo).
- Calidad de la solución: `optimo_verificado` y `brecha_puntos`.

Errores: HTTP 422 si los datos son inválidos; HTTP 429 si hay más de 1 cálculo simultáneo o más de 30
por hora desde una misma IP.

---

## 7. Datos y créditos

- Tiempos de espera históricos y catálogo de atracciones: API pública de **themeparks.wiki**.
- Mapa derivado de **© OpenStreetMap contributors** (licencia ODbL).
- Proyecto académico sin afiliación con The Walt Disney Company.
