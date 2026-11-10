#!/usr/bin/env bash
# Carga la BD de Ruta Óptima en Supabase a partir de db/01..03 (transformados en vuelo,
# sin modificar los archivos), activa RLS y crea el rol de solo lectura ruta_api.
#
# Uso:  scripts/supabase_cargar.sh [--reset]
#   --reset  hace DROP de las 3 tablas antes de cargar (si no, aborta si ya existen).
#
# Lee las credenciales de .env.supabase (SUPABASE_SESSION_URL, SUPABASE_TRANSACTION_URL).
# Si RUTA_API_TRANSACTION_URL no existe, genera la contraseña de ruta_api y añade esa
# variable al final de .env.supabase (>>). Nunca imprime URLs ni contraseñas.
#
# IMPORTANTE: no ejecutar con `bash -x` ni añadir `set -x` (expondría los secretos).
set -euo pipefail
set +x

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$RAIZ/.env.supabase"
DB_DIR="$RAIZ/db"

RESET=0
for arg in "$@"; do
  case "$arg" in
    --reset) RESET=1 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Argumento desconocido: $arg" >&2; exit 2 ;;
  esac
done

[ -f "$ENV_FILE" ] || { echo "ERROR: falta .env.supabase en la raíz del repo." >&2; exit 1; }
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
: "${SUPABASE_SESSION_URL:?falta SUPABASE_SESSION_URL en .env.supabase}"
: "${SUPABASE_TRANSACTION_URL:?falta SUPABASE_TRANSACTION_URL en .env.supabase}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# psql contra la Session URL como postgres. La URL va como argumento, nunca se imprime.
psql_admin() { psql -X -q -v ON_ERROR_STOP=1 -P pager=off -d "$SUPABASE_SESSION_URL" "$@"; }

fallo() {  # $1 = paso, $2 = código de salida, $3 = archivo con stderr de psql
  echo "ERROR en: $1 (código de salida $2)" >&2
  [ -s "${3:-/dev/null}" ] && sed 's/^/  psql: /' "$3" >&2
  exit 1
}

TABLAS="tiempos_espera, conexiones_parques, atracciones"

# ---------------------------------------------------------------------------
# 0. Servidor y estado previo
# ---------------------------------------------------------------------------
version="$(psql_admin -At -c "SHOW server_version" 2>"$TMP/err")" || fallo "conexión (Session URL)" $? "$TMP/err"
echo "Servidor Supabase: PostgreSQL $version"

estado="$(psql_admin -At -F'|' 2>"$TMP/err" <<'SQL'
SELECT t,
       CASE WHEN to_regclass('public.' || t) IS NULL THEN -1
            ELSE (xpath('/row/c/text()',
                  query_to_xml(format('SELECT count(*) AS c FROM public.%I', t), false, true, '')))[1]::text::int
       END
FROM unnest(ARRAY['atracciones','conexiones_parques','tiempos_espera']) AS t;
SQL
)" || fallo "pre-chequeo de tablas" $? "$TMP/err"

existentes="$(awk -F'|' '$2 >= 0' <<<"$estado" | wc -l)"
if [ "$existentes" -gt 0 ]; then
  if [ "$RESET" -eq 1 ]; then
    echo "--reset: eliminando las tablas existentes ($existentes de 3)…"
    psql_admin -c "DROP TABLE IF EXISTS $TABLAS CASCADE" 2>"$TMP/err" || fallo "DROP --reset" $? "$TMP/err"
  else
    echo "ABORTADO: ya existen $existentes de 3 tablas en Supabase (tabla|filas):" >&2
    awk -F'|' '$2 >= 0 {print "  " $1 " | " $2}' <<<"$estado" >&2
    echo "Si quieres recargar desde cero, ejecuta: scripts/supabase_cargar.sh --reset" >&2
    exit 1
  fi
fi

# ---------------------------------------------------------------------------
# 1. DDL + seed en una sola transacción
#    01: solo el DDL (sin CREATE DATABASE ni \c). 02: sin \c. 01 no termina en \n.
# ---------------------------------------------------------------------------
echo "Cargando 01 (DDL) + 02 (seed)…"
{
  sed -e '/^CREATE DATABASE/d' -e '/^\\c /d' "$DB_DIR/01-init.sql"
  printf '\n'
  sed -e '/^\\c /d' "$DB_DIR/02-seed.sql"
} | psql_admin -1 -f - >/dev/null 2>"$TMP/err" || fallo "carga de 01+02" $? "$TMP/err"

# ---------------------------------------------------------------------------
# 2. 03 en una sesión aparte (trae su propio BEGIN/COMMIT y el seed deja
#    client_min_messages=warning y search_path='' en su sesión).
# ---------------------------------------------------------------------------
echo "Aplicando 03 (corrección de conexiones)…"
sed -e '/^\\c /d' "$DB_DIR/03-correccion-conexiones.sql" \
  | psql -X -v ON_ERROR_STOP=1 -P pager=off -d "$SUPABASE_SESSION_URL" -f - >/dev/null 2>"$TMP/03.log" \
  || fallo "03-correccion-conexiones" $? "$TMP/03.log"
aviso03="$(grep -o '03: OK.*' "$TMP/03.log" || true)"
[ -n "$aviso03" ] || fallo "03: no apareció el NOTICE '03: OK'" 1 "$TMP/03.log"
echo "  NOTICE: $aviso03"

# ---------------------------------------------------------------------------
# 3. Contraseña y URL de ruta_api (solo letras y números)
# ---------------------------------------------------------------------------
if [ -n "${RUTA_API_TRANSACTION_URL:-}" ]; then
  echo "RUTA_API_TRANSACTION_URL ya existe en .env.supabase: se reutiliza su contraseña."
  RUTA_API_PW="$(python3 -I -c 'import os,urllib.parse as u; print(u.unquote(u.urlsplit(os.environ["RUTA_API_TRANSACTION_URL"]).password or ""))')"
  [ -n "$RUTA_API_PW" ] || { echo "ERROR: RUTA_API_TRANSACTION_URL no trae contraseña." >&2; exit 1; }
else
  RUTA_API_PW="$(openssl rand -base64 64 | tr -dc 'A-Za-z0-9' | head -c 32)"
  [ "${#RUTA_API_PW}" -eq 32 ] || { echo "ERROR: no se pudo generar la contraseña." >&2; exit 1; }
  RUTA_API_TRANSACTION_URL="$(RUTA_API_PW="$RUTA_API_PW" python3 -I - <<'PY'
import os, sys, urllib.parse as u
p = u.urlsplit(os.environ["SUPABASE_TRANSACTION_URL"])
usuario = p.username or ""
if not usuario.startswith("postgres.") or not p.hostname:
    sys.exit("SUPABASE_TRANSACTION_URL no tiene el formato del pooler (usuario postgres.<ref>)")
ref = usuario.split(".", 1)[1]
netloc = f"ruta_api.{ref}:{os.environ['RUTA_API_PW']}@{p.hostname}:{p.port or 6543}"
print(u.urlunsplit((p.scheme, netloc, p.path or "/postgres", p.query, "")))
PY
)" || { echo "ERROR: no se pudo construir RUTA_API_TRANSACTION_URL." >&2; exit 1; }
  printf '\nRUTA_API_TRANSACTION_URL=%s\n' "$RUTA_API_TRANSACTION_URL" >> "$ENV_FILE"
  echo "RUTA_API_TRANSACTION_URL añadida al final de .env.supabase (no se imprime)."
fi

# ---------------------------------------------------------------------------
# 4. Seguridad: RLS (sin FORCE) + rol ruta_api con SELECT y política de lectura
# ---------------------------------------------------------------------------
echo "Activando RLS y configurando ruta_api…"
psql_admin -v pw="$RUTA_API_PW" -f - >/dev/null 2>"$TMP/err" <<'SQL' || fallo "seguridad (RLS / ruta_api)" $? "$TMP/err"
BEGIN;
ALTER TABLE public.atracciones        ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conexiones_parques ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tiempos_espera     ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ruta_api') THEN
    CREATE ROLE ruta_api LOGIN;
  END IF;
END $$;
ALTER ROLE ruta_api WITH LOGIN PASSWORD :'pw';
-- Supabase trae extra_float_digits = 0 (15 dígitos); el Postgres 16 local usa 1
-- (salida exacta). Con 1, /api/park devuelve las mismas coordenadas que en local.
ALTER ROLE ruta_api SET extra_float_digits = 1;

GRANT USAGE ON SCHEMA public TO ruta_api;
GRANT SELECT ON public.atracciones, public.conexiones_parques, public.tiempos_espera TO ruta_api;

DROP POLICY IF EXISTS lectura_api ON public.atracciones;
DROP POLICY IF EXISTS lectura_api ON public.conexiones_parques;
DROP POLICY IF EXISTS lectura_api ON public.tiempos_espera;
CREATE POLICY lectura_api ON public.atracciones        FOR SELECT TO ruta_api USING (true);
CREATE POLICY lectura_api ON public.conexiones_parques FOR SELECT TO ruta_api USING (true);
CREATE POLICY lectura_api ON public.tiempos_espera     FOR SELECT TO ruta_api USING (true);
COMMIT;
SQL
unset RUTA_API_PW

# ---------------------------------------------------------------------------
# 5. Verificación
# ---------------------------------------------------------------------------
Q_CONTEOS="SELECT (SELECT count(*) FROM atracciones), (SELECT count(*) FROM conexiones_parques), (SELECT count(*) FROM tiempos_espera)"
Q_GRAFO="SELECT count(DISTINCT atraccion_1_id), count(DISTINCT LEAST(atraccion_1_id, atraccion_2_id) || '|' || GREATEST(atraccion_1_id, atraccion_2_id)) FROM conexiones_parques"

echo "Verificación:"
c_admin="$(psql_admin -At -F'|' -c "$Q_CONTEOS" 2>"$TMP/err")" || fallo "conteos (postgres)" $? "$TMP/err"
g_admin="$(psql_admin -At -F'|' -c "$Q_GRAFO" 2>"$TMP/err")" || fallo "grafo (postgres)" $? "$TMP/err"
rls="$(psql_admin -At -c "SELECT string_agg(relname || '=' || relrowsecurity::text, ', ' ORDER BY relname) FROM pg_class WHERE relname IN ('atracciones','conexiones_parques','tiempos_espera') AND relnamespace = 'public'::regnamespace" 2>"$TMP/err")" || fallo "estado RLS" $? "$TMP/err"
echo "  postgres (Session pooler)     conteos: $c_admin   nodos|aristas: $g_admin"
echo "  RLS: $rls"

# ruta_api por el Transaction pooler (reintenta: el pooler puede tardar en ver el rol nuevo)
psql_ruta() { psql -X -q -v ON_ERROR_STOP=1 -P pager=off -d "$RUTA_API_TRANSACTION_URL" "$@"; }
c_ruta=""
for intento in 1 2 3 4 5 6; do
  if c_ruta="$(psql_ruta -At -F'|' -c "$Q_CONTEOS" 2>"$TMP/err")"; then break; fi
  c_ruta=""; sleep 5
done
[ -n "$c_ruta" ] || fallo "conteos como ruta_api (Transaction pooler)" 1 "$TMP/err"
echo "  ruta_api (Transaction pooler) conteos: $c_ruta"

if psql_ruta -c "INSERT INTO atracciones (id, nombre, entitytype) VALUES ('_prueba_', '_prueba_', 'X')" >/dev/null 2>"$TMP/err"; then
  echo "ERROR: ruta_api pudo escribir en atracciones (debería ser solo lectura)." >&2
  psql_admin -c "DELETE FROM atracciones WHERE id = '_prueba_'" >/dev/null 2>&1 || true
  exit 1
fi
echo "  ruta_api INSERT rechazado: $(head -1 "$TMP/err" | sed 's/^psql:[^:]*: //')"

ok=1
[ "$c_admin" = "38|150|188" ] || { echo "ERROR: conteos postgres = $c_admin (se esperaba 38|150|188)" >&2; ok=0; }
[ "$g_admin" = "37|39" ]      || { echo "ERROR: grafo = $g_admin (se esperaba 37|39)" >&2; ok=0; }
if [ "$c_ruta" != "38|150|188" ]; then
  echo "ERROR: conteos ruta_api = $c_ruta (se esperaba 38|150|188; si da 0|0|0 falta la política RLS)" >&2
  ok=0
fi
[ "$ok" -eq 1 ] || exit 1
echo "OK: Supabase cargado y verificado."
