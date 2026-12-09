"""Benchmark del OP libre: el MILP elige qué visitar (obligatorias=[]) en una grilla fecha×hora.

Por instancia (fecha, hora de inicio):
  T_max = cierre − hora; candidatas = api.candidatas.candidatas_op_fecha(fecha).
  - Si ni la atracción más barata cabe (min_j t(entrada, j) > T_max) → "sin_tiempo" sin
    llamar al solver.
  - Si no, resolver_op(inst, T_max, obligatorias=[]) corre en un SUBPROCESO (fork) que se
    mata al vencer --timeout → "timeout". El modelo y la llamada a milp no se tocan
    (ni time_limit ni options): el corte es externo.

Ejecución secuencial. Cada fila se agrega al CSV apenas termina, así que un corte deja los
resultados parciales. Al final se escribe el resumen .md junto al CSV.

Uso:
  .venv/bin/python scripts/benchmark_op.py                       # grilla completa
  .venv/bin/python scripts/benchmark_op.py --fechas 2026-11-02 --paso-min 30
  .venv/bin/python scripts/benchmark_op.py --instancias "2026-11-01 21:00,2026-11-02 19:00"
  .venv/bin/python scripts/benchmark_op.py --solo-lentas 5       # re-ejecuta aisladas
  ... | tee reports/benchmark_op.log
"""
import argparse
import csv
import datetime
import multiprocessing
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from api import config, datos  # noqa: E402
from api.candidatas import candidatas_op_fecha  # noqa: E402
from api.optimizador import construir_instancia, reconstruir_itinerario, resolver_op  # noqa: E402
from api.planificador import a_hora, hm  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_DEFECTO = os.path.join(RAIZ, "reports", "benchmark_op.csv")
COLUMNAS = [
    "fecha", "hora", "t_max", "n_candidatas", "n_visitadas", "tiempo_total_min",
    "segundos", "estado", "modo",
]
MARGEN_CIERRE_MIN = 30


# ---------------------------------------------------------------------------
# Instancias
# ---------------------------------------------------------------------------
def grilla(fechas, paso_min):
    """(fecha, hora) desde la apertura hasta cierre − 30 min, cada `paso_min`."""
    instancias = []
    for fecha in fechas:
        apertura, cierre = config.HORARIOS[fecha]
        for minuto in range(hm(apertura), hm(cierre) - MARGEN_CIERRE_MIN + 1, paso_min):
            instancias.append((fecha, a_hora(minuto)))
    return instancias


def parsear_instancias(texto):
    instancias = []
    for parte in texto.split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            fecha, hora = parte.split()
        except ValueError:
            sys.exit(f"Instancia inválida {parte!r}: se espera 'YYYY-MM-DD HH:MM'.")
        validar_fecha(fecha)
        instancias.append((fecha, a_hora(hm(hora))))
    return instancias


def validar_fecha(fecha):
    if fecha not in config.HORARIOS:
        sys.exit(f"Fecha sin horario oficial: {fecha!r}. Disponibles: {sorted(config.HORARIOS)}.")


class Datos:
    """Carga la BD una vez por fecha (filas + candidatas) y una vez las conexiones."""

    def __init__(self):
        self.conexiones = datos.cargar_conexiones()
        self._por_fecha = {}

    def de(self, fecha):
        if fecha not in self._por_fecha:
            with datos.cursor() as cur:
                rows = datos.cargar_atracciones(fecha, cur)
                ids, _excluidas = candidatas_op_fecha(fecha, cur)
            self._por_fecha[fecha] = (rows, ids)
        return self._por_fecha[fecha]


# ---------------------------------------------------------------------------
# Resolución en subproceso
# ---------------------------------------------------------------------------
def _hijo(conn, inst, t_max):
    try:
        inicio = time.perf_counter()
        salida = resolver_op(inst, t_max, obligatorias=[])
        segundos = time.perf_counter() - inicio
        if not salida.success:
            conn.send({"estado": "infactible", "segundos": segundos})
            return
        pasos = reconstruir_itinerario(inst, salida.res.x)
        conn.send({
            "estado": "ok",
            "segundos": segundos,
            "n_visitadas": salida.total_juegos,
            "tiempo_total_min": pasos[-1]["acumulado_min"] if pasos else 0,
        })
    except BaseException as e:  # noqa: BLE001 — se informa al padre como "error"
        conn.send({"estado": "error", "detalle": repr(e)})
    finally:
        conn.close()


def resolver_con_timeout(inst, t_max, timeout):
    ctx = multiprocessing.get_context("fork")
    recibir, enviar = ctx.Pipe(duplex=False)
    proceso = ctx.Process(target=_hijo, args=(enviar, inst, t_max))
    inicio = time.perf_counter()
    proceso.start()
    enviar.close()
    try:
        if recibir.poll(timeout):
            try:
                msg = recibir.recv()
            except EOFError:  # el hijo murió sin responder
                msg = {"estado": "error", "detalle": f"exitcode={proceso.exitcode}"}
        else:
            proceso.kill()
            msg = {"estado": "timeout", "segundos": time.perf_counter() - inicio}
    finally:
        proceso.join()
        recibir.close()
    if msg["estado"] == "error":
        msg.setdefault("segundos", time.perf_counter() - inicio)
        print(f"    error en el subproceso: {msg.get('detalle')}", flush=True)
    return msg


def correr_instancia(fecha, hora, cache, timeout, modo):
    rows, ids = cache.de(fecha)
    _apertura, cierre = config.HORARIOS[fecha]
    t_max = hm(cierre) - hm(hora)
    inst = construir_instancia(rows, cache.conexiones, candidatos=ids, prioritarias=())
    fila = {
        "fecha": fecha, "hora": hora, "t_max": t_max,
        "n_candidatas": len(inst.juegos_candidatos),
        "n_visitadas": "", "tiempo_total_min": "", "segundos": 0.0, "modo": modo,
    }
    minimo = min(inst.t[inst.id_entrada, j] for j in inst.juegos_candidatos)
    if minimo > t_max:
        fila.update(estado="sin_tiempo", n_visitadas=0, tiempo_total_min=0)
        return fila
    msg = resolver_con_timeout(inst, t_max, timeout)
    fila["estado"] = msg["estado"]
    fila["segundos"] = msg["segundos"]
    if msg["estado"] == "ok":
        fila["n_visitadas"] = msg["n_visitadas"]
        fila["tiempo_total_min"] = msg["tiempo_total_min"]
    return fila


# ---------------------------------------------------------------------------
# CSV y reporte
# ---------------------------------------------------------------------------
def iniciar_csv(ruta):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=COLUMNAS).writeheader()


def agregar_fila(ruta, fila):
    fila = dict(fila, segundos=f"{float(fila['segundos']):.3f}")
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=COLUMNAS).writerow(fila)
        f.flush()
        os.fsync(f.fileno())


def leer_csv(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _tabla(filas):
    lineas = [
        "| fecha | hora | T_max | candidatas | visitadas | tiempo total | segundos | estado |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in filas:
        lineas.append(
            f"| {r['fecha']} | {r['hora']} | {r['t_max']} | {r['n_candidatas']} | "
            f"{r['n_visitadas']} | {r['tiempo_total_min']} | {float(r['segundos']):.2f} | {r['estado']} |"
        )
    return lineas


def escribir_reporte(ruta_csv, timeout):
    filas = leer_csv(ruta_csv)
    grilla_ = [r for r in filas if r["modo"] == "grilla"]
    aisladas = [r for r in filas if r["modo"] == "aislada"]
    con_solver = [r for r in grilla_ if r["estado"] != "sin_tiempo"]
    segs = [float(r["segundos"]) for r in con_solver]
    conteo = {}
    for r in grilla_:
        conteo[r["estado"]] = conteo.get(r["estado"], 0) + 1

    ruta_abs = os.path.abspath(ruta_csv)
    nombre_csv = os.path.relpath(ruta_abs, RAIZ) if ruta_abs.startswith(RAIZ + os.sep) else ruta_abs
    lineas = [
        "# Benchmark del OP libre (obligatorias = [])",
        "",
        f"Generado: {datetime.datetime.now().isoformat(timespec='seconds')} · "
        f"CSV: `{nombre_csv}` · timeout por instancia: {timeout:g} s.",
        "",
        "Los segundos son los de `resolver_op` medidos dentro del subproceso (reloj de pared "
        "del padre si hubo timeout). Las estadísticas excluyen las instancias `sin_tiempo`, "
        "que no llaman al solver.",
        "",
        f"- Instancias (grilla): **{len(grilla_)}** — "
        + ", ".join(f"{k}: {v}" for k, v in sorted(conteo.items())),
        f"- Con solver: {len(con_solver)}",
    ]
    if segs:
        lineas += [
            f"- Máximo: **{max(segs):.2f} s**",
            f"- p95: **{float(np.percentile(segs, 95)):.2f} s**",
            f"- Mediana: **{statistics.median(segs):.2f} s**",
        ]
    lineas += [
        f"- Timeouts: **{conteo.get('timeout', 0)}**",
        "",
        "## Las 5 más lentas",
        "",
    ]
    lentas = sorted(con_solver, key=lambda r: float(r["segundos"]), reverse=True)[:5]
    lineas += _tabla(lentas) if lentas else ["(sin instancias con solver)"]
    if aisladas:
        lineas += ["", "## Re-ejecuciones aisladas (--solo-lentas)", ""] + _tabla(aisladas)
    ruta_md = os.path.splitext(ruta_csv)[0] + ".md"
    with open(ruta_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return ruta_md


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--paso-min", type=int, default=60, help="paso de la grilla en minutos (60)")
    p.add_argument("--timeout", type=float, default=120, help="segundos por instancia (120)")
    p.add_argument("--fechas", default=None, help="fechas separadas por coma (default: todas)")
    p.add_argument("--solo-lentas", type=int, default=None, metavar="N",
                   help="re-ejecuta aisladas las N más lentas del CSV existente")
    p.add_argument("--instancias", default=None,
                   help='lista explícita "YYYY-MM-DD HH:MM,..." en vez de la grilla')
    p.add_argument("--csv", default=CSV_DEFECTO, help="ruta del CSV (el .md va al lado)")
    args = p.parse_args()

    if args.paso_min <= 0:
        sys.exit("--paso-min debe ser positivo.")

    if args.solo_lentas is not None:
        if not os.path.exists(args.csv):
            sys.exit(f"No existe {args.csv}: corre primero la grilla.")
        previas = [
            r for r in leer_csv(args.csv)
            if r["modo"] == "grilla" and r["estado"] != "sin_tiempo"
        ]
        previas.sort(key=lambda r: float(r["segundos"]), reverse=True)
        instancias = [(r["fecha"], r["hora"]) for r in previas[:args.solo_lentas]]
        modo = "aislada"
    else:
        if args.instancias:
            instancias = parsear_instancias(args.instancias)
        else:
            fechas = sorted(config.HORARIOS)
            if args.fechas:
                fechas = [f.strip() for f in args.fechas.split(",") if f.strip()]
                for f in fechas:
                    validar_fecha(f)
            instancias = grilla(fechas, args.paso_min)
        modo = "grilla"
        iniciar_csv(args.csv)

    cache = Datos()
    total = len(instancias)
    print(f"{total} instancias · modo={modo} · timeout={args.timeout:g}s · csv={args.csv}", flush=True)
    inicio = time.perf_counter()
    for i, (fecha, hora) in enumerate(instancias, start=1):
        fila = correr_instancia(fecha, hora, cache, args.timeout, modo)
        agregar_fila(args.csv, fila)
        print(
            f"{i}/{total} {fecha} {hora} T_max={fila['t_max']} {fila['estado']} "
            f"{float(fila['segundos']):.2f}s",
            flush=True,
        )

    ruta_md = escribir_reporte(args.csv, args.timeout)
    print(f"Listo en {time.perf_counter() - inicio:.1f}s · resumen: {ruta_md}", flush=True)


if __name__ == "__main__":
    main()
