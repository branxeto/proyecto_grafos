"""Experimento: rendimiento de formulaciones equivalentes del OP libre (F0–F3).

Instancias por defecto: las 10 más lentas de reports/benchmark_op.csv (modo grilla, estado
ok) + 5 al azar del resto (semilla fija). T_max = cierre − hora, candidatas =
api.candidatas.candidatas_op_fecha(fecha), obligatorias = [].

Cada instancia × variante corre en un SUBPROCESO (fork), en secuencia, que se mata al vencer
--timeout (corte externo: milp se llama sin time_limit ni opciones).

Validez: por instancia, n_visitadas debe coincidir en todas las variantes que terminen
(referencia: F0 si terminó; si no, la moda). Si difiere → INVÁLIDA. El tiempo total puede
diferir solo dentro de la tolerancia del gap de HiGHS (mip_rel_gap = 1e-4 sobre el objetivo):
delta_min = tiempo − tiempo_ref y tol_min = tolerancia(obj_ref) + tolerancia(obj); si
|delta_min| > tol_min → FUERA_TOL (también cuenta como inválida).

Las filas de una instancia se agregan al CSV cuando terminan sus variantes; al final se
escribe el resumen .md junto al CSV.

Uso:
  .venv/bin/python scripts/experimento_formulaciones.py
  .venv/bin/python scripts/experimento_formulaciones.py --instancias "2026-11-01 21:00" --csv /ruta/x.csv
  .venv/bin/python scripts/experimento_formulaciones.py --solo-reporte   # rehace el .md
"""
import argparse
import collections
import datetime
import csv
import math
import multiprocessing
import os
import random
import statistics
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from api import config  # noqa: E402
from api.formulaciones import VARIANTES, resolver_op_variante, tolerancia_min  # noqa: E402
from api.optimizador import construir_instancia, reconstruir_itinerario  # noqa: E402
from api.planificador import hm  # noqa: E402
from scripts.benchmark_op import Datos, leer_csv, parsear_instancias  # noqa: E402

BENCHMARK_CSV = os.path.join(RAIZ, "reports", "benchmark_op.csv")
CSV_DEFECTO = os.path.join(RAIZ, "reports", "experimento_formulaciones.csv")
N_LENTAS = 10
N_AZAR = 5
SEMILLA = 20261209
COLUMNAS = [
    "fecha", "hora", "origen", "t_max", "n_candidatas", "variante", "n_vars", "n_filas",
    "nodos_quitados", "arcos_quitados", "segundos", "segundos_milp", "nodos_bb",
    "n_visitadas", "tiempo_total_min", "objetivo", "estado", "delta_min", "tol_min", "validez",
]


# ---------------------------------------------------------------------------
# Instancias
# ---------------------------------------------------------------------------
def instancias_por_defecto():
    previas = [
        r for r in leer_csv(BENCHMARK_CSV) if r["modo"] == "grilla" and r["estado"] == "ok"
    ]
    previas.sort(key=lambda r: float(r["segundos"]), reverse=True)
    lentas = previas[:N_LENTAS]
    azar = random.Random(SEMILLA).sample(previas[N_LENTAS:], N_AZAR)
    azar.sort(key=lambda r: (r["fecha"], r["hora"]))
    return [(r["fecha"], r["hora"], "lenta") for r in lentas] + [
        (r["fecha"], r["hora"], "azar") for r in azar
    ]


# ---------------------------------------------------------------------------
# Resolución en subproceso
# ---------------------------------------------------------------------------
def _hijo(conn, inst, t_max, variante):
    try:
        inicio = time.perf_counter()
        r = resolver_op_variante(inst, t_max, variante)
        segundos = time.perf_counter() - inicio
        msg = {
            "segundos": segundos,
            "segundos_milp": r.segundos_milp,
            "n_vars": r.n_vars,
            "n_filas": r.n_filas,
            "nodos_quitados": r.modelo.nodos_quitados,
            "arcos_quitados": r.modelo.arcos_quitados,
            "nodos_bb": getattr(r.res, "mip_node_count", ""),
        }
        if not r.success:
            msg["estado"] = "infactible"
        else:
            pasos = reconstruir_itinerario(inst, r.sol)
            msg.update(
                estado="ok",
                n_visitadas=r.total_juegos,
                tiempo_total_min=pasos[-1]["acumulado_min"] if pasos else 0,
                objetivo=float(r.res.fun),
            )
        conn.send(msg)
    except BaseException as e:  # noqa: BLE001 — se informa al padre como "error"
        conn.send({"estado": "error", "detalle": repr(e)})
    finally:
        conn.close()


def resolver_con_timeout(inst, t_max, variante, timeout):
    ctx = multiprocessing.get_context("fork")
    recibir, enviar = ctx.Pipe(duplex=False)
    proceso = ctx.Process(target=_hijo, args=(enviar, inst, t_max, variante))
    inicio = time.perf_counter()
    proceso.start()
    enviar.close()
    try:
        if recibir.poll(timeout):
            try:
                msg = recibir.recv()
            except EOFError:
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


# ---------------------------------------------------------------------------
# Validez
# ---------------------------------------------------------------------------
def validar(filas):
    """Completa delta_min, tol_min y validez en las filas (dicts) de UNA instancia."""
    ok = [f for f in filas if f["estado"] == "ok"]
    for f in filas:
        f.update(delta_min="", tol_min="", validez="")
    if not ok:
        return
    ref = next((f for f in ok if f["variante"] == "F0"), None)
    if ref is None:
        n_moda = collections.Counter(f["n_visitadas"] for f in ok).most_common(1)[0][0]
        ref = next(f for f in ok if f["n_visitadas"] == n_moda)
    t_max = ref["t_max"]
    for f in ok:
        if f["n_visitadas"] != ref["n_visitadas"]:
            f["validez"] = "INVÁLIDA"
            continue
        delta = f["tiempo_total_min"] - ref["tiempo_total_min"]
        tol = tolerancia_min(ref["objetivo"], t_max) + tolerancia_min(f["objetivo"], t_max)
        f["delta_min"] = round(delta, 3)
        f["tol_min"] = round(tol, 3)
        f["validez"] = "ok" if abs(delta) <= tol + 1e-9 else "FUERA_TOL"


def correr_instancia(fecha, hora, origen, cache, variantes, timeout):
    rows, ids = cache.de(fecha)
    _apertura, cierre = config.HORARIOS[fecha]
    t_max = hm(cierre) - hm(hora)
    inst = construir_instancia(rows, cache.conexiones, candidatos=ids, prioritarias=())
    filas = []
    for variante in variantes:
        msg = resolver_con_timeout(inst, t_max, variante, timeout)
        fila = {c: "" for c in COLUMNAS}
        fila.update(
            fecha=fecha, hora=hora, origen=origen, t_max=t_max,
            n_candidatas=len(inst.juegos_candidatos), variante=variante,
        )
        fila.update({k: v for k, v in msg.items() if k in COLUMNAS})
        filas.append(fila)
        print(
            f"    {variante}: {fila['estado']} {float(fila['segundos']):.2f}s "
            f"n={fila['n_visitadas']} T={fila['tiempo_total_min']}",
            flush=True,
        )
    validar(filas)
    return filas


# ---------------------------------------------------------------------------
# CSV y reporte
# ---------------------------------------------------------------------------
def iniciar_csv(ruta):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=COLUMNAS).writeheader()


def agregar_filas(ruta, filas):
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        for fila in filas:
            fila = dict(fila)
            for k in ("segundos", "segundos_milp"):
                if fila[k] != "":
                    fila[k] = f"{float(fila[k]):.3f}"
            if fila["objetivo"] != "":
                fila["objetivo"] = f"{float(fila['objetivo']):.9f}"
            w.writerow(fila)
        f.flush()
        os.fsync(f.fileno())


def _celda(r, timeout):
    if r is None:
        return "—"
    if r["estado"] == "timeout":
        return f">{timeout:g}"
    if r["estado"] != "ok":
        return r["estado"]
    marca = {"INVÁLIDA": " ✗", "FUERA_TOL": " ⚠"}.get(r["validez"], "")
    return f"{float(r['segundos']):.2f}{marca}"


def escribir_reporte(ruta_csv, timeout):
    filas = leer_csv(ruta_csv)
    variantes = [v for v in VARIANTES if any(r["variante"] == v for r in filas)]
    por_inst = collections.OrderedDict()
    for r in filas:
        por_inst.setdefault((r["fecha"], r["hora"]), {})[r["variante"]] = r

    ruta_abs = os.path.abspath(ruta_csv)
    nombre_csv = os.path.relpath(ruta_abs, RAIZ) if ruta_abs.startswith(RAIZ + os.sep) else ruta_abs
    lineas = [
        "# Experimento: formulaciones equivalentes del OP libre (F0–F3)",
        "",
        f"Generado: {datetime.datetime.now().isoformat(timespec='seconds')} · "
        f"CSV: `{nombre_csv}` · timeout por corrida: {timeout:g} s · "
        f"instancias: {len(por_inst)}.",
        "",
        "- **F0**: `resolver_op` (control). **F1**: F0 + preprocesamiento exacto + cortes "
        "x_ij + x_ji ≤ 1. **F2**: F1 con MTZ de Desrochers–Laporte. **F3**: F1 con MTZ por "
        "tiempo.",
        "- Segundos: `resolver_op_variante` completo (armado + `milp`) medido en el subproceso.",
        "- ✗ = INVÁLIDA (n_visitadas distinto de la referencia); ⚠ = tiempo total fuera de la "
        "tolerancia del gap de HiGHS.",
        "",
        "## Segundos por instancia",
        "",
        "| fecha | hora | origen | T_max | visitadas | " + " | ".join(variantes) + " |",
        "|---|---|---|---:|---:|" + "---:|" * len(variantes),
    ]
    for (fecha, hora), vs in por_inst.items():
        cualquiera = next(iter(vs.values()))
        ref = vs.get("F0") if vs.get("F0", {}).get("estado") == "ok" else next(
            (r for r in vs.values() if r["validez"] == "ok"), None
        )
        lineas.append(
            f"| {fecha} | {hora} | {cualquiera['origen']} | {cualquiera['t_max']} | "
            f"{ref['n_visitadas'] if ref else '—'} | "
            + " | ".join(_celda(vs.get(v), timeout) for v in variantes)
            + " |"
        )

    lineas += [
        "",
        "## Resumen por variante",
        "",
        "Máximo y mediana sobre las corridas terminadas. Speedup medio = media geométrica de "
        "seg(F0)/seg(Fk) sobre las instancias donde ambas terminaron.",
        "",
        "| variante | vars × filas (mediana) | terminadas | timeouts | máx s | mediana s | "
        "speedup medio vs F0 | máx \\|Δ\\| min | inválidas |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for v in variantes:
        corridas = [vs[v] for vs in por_inst.values() if v in vs]
        ok = [r for r in corridas if r["estado"] == "ok"]
        segs = [float(r["segundos"]) for r in ok]
        timeouts = sum(r["estado"] == "timeout" for r in corridas)
        invalidas = sum(r["validez"] in ("INVÁLIDA", "FUERA_TOL") for r in corridas)
        razones = [
            float(vs["F0"]["segundos"]) / float(vs[v]["segundos"])
            for vs in por_inst.values()
            if v in vs and "F0" in vs
            and vs[v]["estado"] == "ok" and vs["F0"]["estado"] == "ok"
            and float(vs[v]["segundos"]) > 0
        ]
        speedup = math.exp(statistics.fmean(math.log(x) for x in razones)) if razones else None
        deltas = [abs(float(r["delta_min"])) for r in ok if r["delta_min"] != ""]
        tamanos = [(int(r["n_vars"]), int(r["n_filas"])) for r in ok if r["n_vars"] != ""]
        tam = (
            f"{statistics.median(a for a, _ in tamanos):g} × "
            f"{statistics.median(b for _, b in tamanos):g}" if tamanos else "—"
        )
        lineas.append(
            f"| {v} | {tam} | {len(ok)}/{len(corridas)} | {timeouts} | "
            f"{max(segs):.2f} | {statistics.median(segs):.2f} | "
            f"{f'{speedup:.2f}×' if speedup else '—'} | "
            f"{f'{max(deltas):g}' if deltas else '—'} | {invalidas} |"
            if segs else
            f"| {v} | {tam} | 0/{len(corridas)} | {timeouts} | — | — | — | — | {invalidas} |"
        )

    ruta_md = os.path.splitext(ruta_csv)[0] + ".md"
    with open(ruta_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return ruta_md


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--instancias", default=None,
                   help='lista explícita "YYYY-MM-DD HH:MM,..." en vez de lentas + azar')
    p.add_argument("--variantes", default=",".join(VARIANTES),
                   help="variantes separadas por coma (F0,F1,F2,F3)")
    p.add_argument("--timeout", type=float, default=180, help="segundos por corrida (180)")
    p.add_argument("--csv", default=CSV_DEFECTO, help="ruta del CSV (el .md va al lado)")
    p.add_argument("--solo-reporte", action="store_true",
                   help="no resuelve nada: rehace el .md desde el CSV existente")
    args = p.parse_args()

    if args.solo_reporte:
        print(f"resumen: {escribir_reporte(args.csv, args.timeout)}")
        return

    variantes = [v.strip() for v in args.variantes.split(",") if v.strip()]
    for v in variantes:
        if v not in VARIANTES:
            sys.exit(f"Variante desconocida {v!r}; opciones: {', '.join(VARIANTES)}.")

    if args.instancias:
        instancias = [(f, h, "manual") for f, h in parsear_instancias(args.instancias)]
    else:
        instancias = instancias_por_defecto()

    iniciar_csv(args.csv)
    cache = Datos()
    total = len(instancias)
    print(
        f"{total} instancias × {len(variantes)} variantes · timeout={args.timeout:g}s · "
        f"csv={args.csv}",
        flush=True,
    )
    inicio = time.perf_counter()
    for i, (fecha, hora, origen) in enumerate(instancias, start=1):
        print(f"{i}/{total} {fecha} {hora} ({origen})", flush=True)
        filas = correr_instancia(fecha, hora, origen, cache, variantes, args.timeout)
        agregar_filas(args.csv, filas)
        malas = [f["variante"] for f in filas if f["validez"] in ("INVÁLIDA", "FUERA_TOL")]
        if malas:
            print(f"    ¡inválidas!: {', '.join(malas)}", flush=True)

    ruta_md = escribir_reporte(args.csv, args.timeout)
    print(f"Listo en {time.perf_counter() - inicio:.1f}s · resumen: {ruta_md}", flush=True)


if __name__ == "__main__":
    main()
