"""Experimento: rendimiento de formulaciones equivalentes del OP libre (F0–F3).

Dos modos:

1) Cardinalidad (por defecto, P_i = 1). Instancias: las 10 más lentas de
   reports/benchmark_op.csv (modo grilla, estado ok) + 5 al azar del resto (semilla fija).
   Validez por n_visitadas. CSV: reports/experimento_formulaciones.csv.

2) Puntajes (--escenarios-puntaje [U,R1,R2]). Puntajes enteros 0–10 por atracción, sobre
   TODAS las atracciones de la fecha ordenadas por id (una atracción tiene el mismo puntaje
   en todas las instancias):
     U  = todos 5;
     R1 = enteros aleatorios 0–10 (semilla 1);
     R2 = enteros aleatorios 1–10 con el 30 % de los ids en 0 (semilla 2).
   Instancias: las 6 más lentas + 2 al azar (semilla fija). CSV:
   reports/experimento_puntajes.csv. Fases (--fase):
     sin-limite: instancias × escenarios × variantes sin time_limit. Validez por Σ P·y.
     limite:     F0 y la variante válida más rápida (menor p95) repiten las corridas con
                 time_limit = --limites (4, 9, 13 s locales ≈ 9, 20, 30 s en Vercel con el
                 factor CPU medido 2,25). Registra estado (optimo/limite), Σ P obtenido,
                 diferencia vs el óptimo sin límite y mip_gap. Lee la fase sin-limite del CSV.
     todo:       ambas.

T_max = cierre − hora, candidatas = api.candidatas.candidatas_op_fecha(fecha),
obligatorias = []. Cada corrida va en un SUBPROCESO (fork), en secuencia, que se mata al
vencer --timeout (corte externo; sin --limites, milp se llama sin opciones).

Validez (por instancia, o por instancia × escenario): referencia = F0 si terminó, si no la
moda. Estado terminal distinto (optimo vs sin_tiempo) o distinto n_visitadas / Σ P·y →
INVÁLIDA. El tiempo total puede diferir solo dentro de la tolerancia del gap de HiGHS
(mip_rel_gap = 1e-4 sobre el objetivo): delta_min = tiempo − tiempo_ref y
tol_min = tolerancia(obj_ref) + tolerancia(obj); si |delta_min| > tol_min → FUERA_TOL
(también cuenta como inválida). "sin_tiempo" coherente entre variantes no es inválida.

Uso:
  .venv/bin/python scripts/experimento_formulaciones.py
  .venv/bin/python scripts/experimento_formulaciones.py --instancias "2026-11-01 21:00" --csv /ruta/x.csv
  .venv/bin/python scripts/experimento_formulaciones.py --escenarios-puntaje | tee reports/experimento_puntajes.log
  .venv/bin/python scripts/experimento_formulaciones.py --escenarios-puntaje --fase limite --limites 4
  .venv/bin/python scripts/experimento_formulaciones.py [--escenarios-puntaje] --solo-reporte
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
CSV_PUNTAJES = os.path.join(RAIZ, "reports", "experimento_puntajes.csv")
N_LENTAS, N_AZAR = 10, 5
N_LENTAS_P, N_AZAR_P = 6, 2
SEMILLA = 20261209
TIMEOUT_CARDINALIDAD, TIMEOUT_PUNTAJES = 180, 120
ESCENARIOS = ("U", "R1", "R2")
LIMITES_DEFECTO = "4,9,13"
FACTOR_VERCEL = 2.25  # CPU Vercel / local medido
TERMINALES = ("optimo", "sin_tiempo", "sin_candidatas")
MALAS = ("INVÁLIDA", "FUERA_TOL")

COLUMNAS = [
    "fecha", "hora", "origen", "t_max", "n_candidatas", "variante", "n_vars", "n_filas",
    "nodos_quitados", "arcos_quitados", "segundos", "segundos_milp", "nodos_bb",
    "n_visitadas", "tiempo_total_min", "objetivo", "estado", "delta_min", "tol_min", "validez",
]
COLUMNAS_P = [
    "fecha", "hora", "origen", "escenario", "t_max", "n_candidatas", "n_candidatas_pos",
    "variante", "time_limit", "n_vars", "n_filas", "nodos_quitados", "arcos_quitados",
    "segundos", "segundos_milp", "nodos_bb", "estado", "optimo_verificado", "mip_gap",
    "cota_dual", "n_visitadas", "puntaje", "tiempo_total_min", "objetivo", "puntaje_ref",
    "dif_puntos", "delta_min", "tol_min", "validez",
]


# ---------------------------------------------------------------------------
# Instancias y escenarios
# ---------------------------------------------------------------------------
def instancias_por_defecto(n_lentas=N_LENTAS, n_azar=N_AZAR):
    previas = [
        r for r in leer_csv(BENCHMARK_CSV) if r["modo"] == "grilla" and r["estado"] == "ok"
    ]
    previas.sort(key=lambda r: float(r["segundos"]), reverse=True)
    lentas = previas[:n_lentas]
    azar = random.Random(SEMILLA).sample(previas[n_lentas:], n_azar)
    azar.sort(key=lambda r: (r["fecha"], r["hora"]))
    return [(r["fecha"], r["hora"], "lenta") for r in lentas] + [
        (r["fecha"], r["hora"], "azar") for r in azar
    ]


def puntajes_escenario(escenario, ids_todos):
    """Puntajes de un escenario sobre todas las atracciones (ordenadas por id)."""
    ids = sorted(ids_todos)
    if escenario == "U":
        return {j: 5 for j in ids}
    if escenario == "R1":
        rnd = random.Random(1)
        return {j: rnd.randint(0, 10) for j in ids}
    if escenario == "R2":
        rnd = random.Random(2)
        ceros = set(rnd.sample(ids, round(0.3 * len(ids))))
        return {j: 0 if j in ceros else rnd.randint(1, 10) for j in ids}
    raise ValueError(f"Escenario desconocido {escenario!r}; opciones: {ESCENARIOS}.")


def preparar(fecha, hora, cache):
    rows, ids = cache.de(fecha)
    _apertura, cierre = config.HORARIOS[fecha]
    t_max = hm(cierre) - hm(hora)
    inst = construir_instancia(rows, cache.conexiones, candidatos=ids, prioritarias=())
    return rows, inst, t_max


# ---------------------------------------------------------------------------
# Resolución en subproceso
# ---------------------------------------------------------------------------
def _num(v):
    return "" if v is None else v


def _hijo(conn, inst, t_max, variante, puntajes, time_limit):
    try:
        inicio = time.perf_counter()
        r = resolver_op_variante(inst, t_max, variante, puntajes=puntajes, time_limit=time_limit)
        segundos = time.perf_counter() - inicio
        msg = {
            "segundos": segundos,
            "segundos_milp": r.segundos_milp,
            "n_vars": r.n_vars,
            "n_filas": r.n_filas,
            "nodos_quitados": r.modelo.nodos_quitados if r.modelo else "",
            "arcos_quitados": r.modelo.arcos_quitados if r.modelo else "",
            "nodos_bb": _num(getattr(r.res, "mip_node_count", None)),
            "estado": r.estado,
            "optimo_verificado": int(r.optimo_verificado),
            "mip_gap": _num(r.mip_gap),
            "cota_dual": _num(r.cota_dual),
        }
        if r.estado in ("sin_tiempo", "sin_candidatas"):
            msg.update(n_visitadas=0, puntaje=0, tiempo_total_min=0)
        elif r.tiene_solucion:
            pasos = reconstruir_itinerario(inst, r.sol)
            msg.update(
                n_visitadas=r.total_juegos,
                puntaje=r.puntaje_total,
                tiempo_total_min=pasos[-1]["acumulado_min"] if pasos else 0,
                objetivo=float(r.res.fun),
            )
        conn.send(msg)
    except BaseException as e:  # noqa: BLE001 — se informa al padre como "error"
        conn.send({"estado": "error", "detalle": repr(e)})
    finally:
        conn.close()


def resolver_con_timeout(inst, t_max, variante, timeout, puntajes=None, time_limit=None):
    ctx = multiprocessing.get_context("fork")
    recibir, enviar = ctx.Pipe(duplex=False)
    proceso = ctx.Process(
        target=_hijo, args=(enviar, inst, t_max, variante, puntajes, time_limit)
    )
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
def validar(filas, clave="n_visitadas"):
    """Completa delta_min, tol_min y validez en las filas (dicts) de UNA instancia (o
    instancia × escenario). `clave`: n_visitadas (cardinalidad) o puntaje (Σ P·y).
    Devuelve la fila de referencia (o None si ninguna terminó)."""
    terminadas = [f for f in filas if f["estado"] in TERMINALES]
    for f in filas:
        f.update(delta_min="", tol_min="", validez="")
    if not terminadas:
        return None
    ref = next((f for f in terminadas if f["variante"] == "F0"), None)
    if ref is None:
        moda = collections.Counter((f["estado"], f[clave]) for f in terminadas).most_common(1)[0][0]
        ref = next(f for f in terminadas if (f["estado"], f[clave]) == moda)
    t_max = ref["t_max"]
    for f in terminadas:
        if f["estado"] != ref["estado"] or f[clave] != ref[clave]:
            f["validez"] = "INVÁLIDA"
            continue
        if f["estado"] != "optimo":
            f["validez"] = "ok"
            continue
        delta = f["tiempo_total_min"] - ref["tiempo_total_min"]
        tol = tolerancia_min(ref["objetivo"], t_max) + tolerancia_min(f["objetivo"], t_max)
        f["delta_min"] = round(delta, 3)
        f["tol_min"] = round(tol, 3)
        f["validez"] = "ok" if abs(delta) <= tol + 1e-9 else "FUERA_TOL"
    return ref


def _imprimir(etiqueta, fila):
    print(
        f"    {etiqueta}: {fila['estado']} {float(fila['segundos']):.2f}s "
        f"n={fila['n_visitadas']}"
        + (f" P={fila['puntaje']}" if "puntaje" in fila else "")
        + f" T={fila['tiempo_total_min']}",
        flush=True,
    )


def correr_instancia(fecha, hora, origen, cache, variantes, timeout):
    _rows, inst, t_max = preparar(fecha, hora, cache)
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
        _imprimir(variante, fila)
    validar(filas)
    return filas


# ---------------------------------------------------------------------------
# Modo puntajes
# ---------------------------------------------------------------------------
def _fila_p(fecha, hora, origen, escenario, t_max, inst, puntajes, variante, time_limit, msg):
    fila = {c: "" for c in COLUMNAS_P}
    fila.update(
        fecha=fecha, hora=hora, origen=origen, escenario=escenario, t_max=t_max,
        n_candidatas=len(inst.juegos_candidatos),
        n_candidatas_pos=sum(puntajes[j] > 0 for j in inst.juegos_candidatos),
        variante=variante, time_limit="" if time_limit is None else f"{time_limit:g}",
    )
    fila.update({k: v for k, v in msg.items() if k in COLUMNAS_P})
    return fila


def fase_sin_limite(instancias, escenarios, variantes, cache, timeout, ruta_csv):
    total = len(instancias)
    for i, (fecha, hora, origen) in enumerate(instancias, start=1):
        rows, inst, t_max = preparar(fecha, hora, cache)
        for escenario in escenarios:
            puntajes = puntajes_escenario(escenario, [r[0] for r in rows])
            print(f"{i}/{total} {fecha} {hora} ({origen}) · {escenario}", flush=True)
            filas = []
            for variante in variantes:
                msg = resolver_con_timeout(inst, t_max, variante, timeout, puntajes=puntajes)
                fila = _fila_p(fecha, hora, origen, escenario, t_max, inst, puntajes,
                               variante, None, msg)
                filas.append(fila)
                _imprimir(variante, fila)
            ref = validar(filas, clave="puntaje")
            if ref is not None:
                for f in filas:
                    f["puntaje_ref"] = ref["puntaje"]
                    if f["puntaje"] != "":
                        f["dif_puntos"] = ref["puntaje"] - f["puntaje"]
            agregar_filas(ruta_csv, filas, COLUMNAS_P)
            malas = [f["variante"] for f in filas if f["validez"] in MALAS]
            if malas:
                print(f"    ¡inválidas!: {', '.join(malas)}", flush=True)


def _p95(xs):
    xs = sorted(xs)
    if len(xs) == 1:
        return xs[0]
    return statistics.quantiles(xs, n=20, method="inclusive")[18]


def variante_mas_rapida(filas_sin_limite):
    """Variante ≠ F0 sin inválidas, timeouts ni errores con menor p95 (desempate: mediana).
    None si no hay ninguna."""
    candidatas = []
    for v in VARIANTES:
        if v == "F0":
            continue
        corridas = [r for r in filas_sin_limite if r["variante"] == v]
        if not corridas or any(
            r["validez"] in MALAS or r["estado"] not in TERMINALES for r in corridas
        ):
            continue
        segs = [float(r["segundos"]) for r in corridas]
        candidatas.append((_p95(segs), statistics.median(segs), v))
    return min(candidatas)[2] if candidatas else None


def fase_limite(ruta_csv, escenarios, instancias_explicitas, variantes_limite, limites,
                cache, timeout):
    previas = [r for r in leer_csv(ruta_csv) if r["time_limit"] == ""]
    if not previas:
        sys.exit(f"No hay corridas sin límite en {ruta_csv}: ejecuta antes --fase sin-limite.")
    if variantes_limite is None:
        rapida = variante_mas_rapida(previas)
        variantes_limite = ["F0"] + ([rapida] if rapida else [])
        print(f"Variantes bajo límite: {', '.join(variantes_limite)} "
              f"(más rápida válida: {rapida or '—'})", flush=True)

    claves = collections.OrderedDict()
    for r in previas:
        if r["escenario"] not in escenarios:
            continue
        if instancias_explicitas and (r["fecha"], r["hora"]) not in instancias_explicitas:
            continue
        claves.setdefault((r["fecha"], r["hora"], r["escenario"]), (r["origen"], r["puntaje_ref"]))

    total = len(claves)
    for i, ((fecha, hora, escenario), (origen, puntaje_ref)) in enumerate(claves.items(), 1):
        rows, inst, t_max = preparar(fecha, hora, cache)
        puntajes = puntajes_escenario(escenario, [r[0] for r in rows])
        print(f"{i}/{total} {fecha} {hora} ({origen}) · {escenario} · ref={puntaje_ref}",
              flush=True)
        filas = []
        for limite in limites:
            for variante in variantes_limite:
                msg = resolver_con_timeout(inst, t_max, variante, max(timeout, limite + 60),
                                           puntajes=puntajes, time_limit=limite)
                fila = _fila_p(fecha, hora, origen, escenario, t_max, inst, puntajes,
                               variante, limite, msg)
                fila["puntaje_ref"] = puntaje_ref
                if puntaje_ref != "" and fila["estado"] not in ("timeout", "error"):
                    obtenido = fila["puntaje"] if fila["puntaje"] != "" else 0
                    fila["dif_puntos"] = int(puntaje_ref) - int(obtenido)
                filas.append(fila)
                _imprimir(f"{variante} @{limite:g}s", fila)
        agregar_filas(ruta_csv, filas, COLUMNAS_P)


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------
def iniciar_csv(ruta, columnas):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=columnas).writeheader()


def agregar_filas(ruta, filas, columnas=COLUMNAS):
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        for fila in filas:
            fila = dict(fila)
            for k in ("segundos", "segundos_milp"):
                if fila[k] != "":
                    fila[k] = f"{float(fila[k]):.3f}"
            for k in ("objetivo", "cota_dual"):
                if fila.get(k, "") != "":
                    fila[k] = f"{float(fila[k]):.9f}"
            if fila.get("mip_gap", "") != "":
                fila["mip_gap"] = f"{float(fila['mip_gap']):.6g}"
            w.writerow(fila)
        f.flush()
        os.fsync(f.fileno())


def _nombre(ruta_csv):
    ruta_abs = os.path.abspath(ruta_csv)
    return os.path.relpath(ruta_abs, RAIZ) if ruta_abs.startswith(RAIZ + os.sep) else ruta_abs


def _celda(r, timeout):
    if r is None:
        return "—"
    if r["estado"] == "timeout":
        return f">{timeout:g}"
    if r["estado"] != "optimo":
        return r["estado"]
    marca = {"INVÁLIDA": " ✗", "FUERA_TOL": " ⚠"}.get(r["validez"], "")
    return f"{float(r['segundos']):.2f}{marca}"


def _speedup(pares):
    """Media geométrica de seg(F0)/seg(Fk) sobre pares (F0, Fk) ambos óptimos."""
    razones = [
        float(a["segundos"]) / float(b["segundos"])
        for a, b in pares
        if a["estado"] == "optimo" and b["estado"] == "optimo" and float(b["segundos"]) > 0
    ]
    return math.exp(statistics.fmean(math.log(x) for x in razones)) if razones else None


# ---------------------------------------------------------------------------
# Reporte (modo cardinalidad)
# ---------------------------------------------------------------------------
def escribir_reporte(ruta_csv, timeout):
    filas = leer_csv(ruta_csv)
    variantes = [v for v in VARIANTES if any(r["variante"] == v for r in filas)]
    por_inst = collections.OrderedDict()
    for r in filas:
        por_inst.setdefault((r["fecha"], r["hora"]), {})[r["variante"]] = r

    lineas = [
        "# Experimento: formulaciones equivalentes del OP libre (F0–F3)",
        "",
        f"Generado: {datetime.datetime.now().isoformat(timespec='seconds')} · "
        f"CSV: `{_nombre(ruta_csv)}` · timeout por corrida: {timeout:g} s · "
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
        ref = vs.get("F0") if vs.get("F0", {}).get("estado") in TERMINALES else next(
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
        ok = [r for r in corridas if r["estado"] in TERMINALES]
        segs = [float(r["segundos"]) for r in ok]
        timeouts = sum(r["estado"] == "timeout" for r in corridas)
        invalidas = sum(r["validez"] in MALAS for r in corridas)
        speedup = _speedup((vs["F0"], vs[v]) for vs in por_inst.values() if v in vs and "F0" in vs)
        deltas = [abs(float(r["delta_min"])) for r in ok if r["delta_min"] != ""]
        tamanos = [(int(r["n_vars"]), int(r["n_filas"])) for r in ok if r["n_vars"] not in ("", "0")]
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
# Reporte (modo puntajes)
# ---------------------------------------------------------------------------
def _pct(a, b):
    return f"{100 * a / b:.0f} %" if b else "—"


def escribir_reporte_puntajes(ruta_csv, timeout):
    filas = leer_csv(ruta_csv)
    sin_lim = [r for r in filas if r["time_limit"] == ""]
    con_lim = [r for r in filas if r["time_limit"] != ""]
    variantes = [v for v in VARIANTES if any(r["variante"] == v for r in sin_lim)]
    escenarios = [e for e in ESCENARIOS if any(r["escenario"] == e for r in filas)]
    # (escenario) → (fecha, hora) → variante → fila
    por_esc = collections.OrderedDict((e, collections.OrderedDict()) for e in escenarios)
    for r in sin_lim:
        por_esc[r["escenario"]].setdefault((r["fecha"], r["hora"]), {})[r["variante"]] = r
    n_inst = len({(r["fecha"], r["hora"]) for r in filas})

    lineas = [
        "# Experimento: formulaciones F0–F3 con puntajes 0–10",
        "",
        f"Generado: {datetime.datetime.now().isoformat(timespec='seconds')} · "
        f"CSV: `{_nombre(ruta_csv)}` · timeout por corrida: {timeout:g} s · "
        f"instancias: {n_inst} · escenarios: {', '.join(escenarios)}.",
        "",
        "- Objetivo: min −Σ P_i·y_i + ε·Σt·x (ε = 1/(2·T_max)); las candidatas con P = 0 se "
        "excluyen antes de armar el modelo.",
        "- Escenarios (puntajes por id de atracción, ordenados): **U** = todos 5; **R1** = "
        "enteros 0–10 (semilla 1); **R2** = 1–10 con el 30 % de los ids en 0 (semilla 2).",
        "- **F0**: `resolver_op` con puntajes. **F1**: F0 + preprocesamiento exacto + cortes "
        "x_ij + x_ji ≤ 1. **F2**: F1 con MTZ de Desrochers–Laporte. **F3**: F1 con MTZ por "
        "tiempo.",
        "- Segundos: `resolver_op_variante` completo (armado + `milp`) en el subproceso. "
        "✗ = INVÁLIDA (Σ P·y o estado distinto de la referencia); ⚠ = tiempo total fuera de "
        "la tolerancia del gap de HiGHS.",
        "",
        "## Sin límite: segundos por instancia",
    ]
    for e, por_inst in por_esc.items():
        lineas += [
            "",
            f"### Escenario {e}",
            "",
            "| fecha | hora | origen | T_max | cand. (P>0) | Σ P óptimo | "
            + " | ".join(variantes) + " |",
            "|---|---|---|---:|---:|---:|" + "---:|" * len(variantes),
        ]
        for (fecha, hora), vs in por_inst.items():
            c = next(iter(vs.values()))
            lineas.append(
                f"| {fecha} | {hora} | {c['origen']} | {c['t_max']} | "
                f"{c['n_candidatas']} ({c['n_candidatas_pos']}) | {c['puntaje_ref'] or '—'} | "
                + " | ".join(_celda(vs.get(v), timeout) for v in variantes)
                + " |"
            )

    lineas += [
        "",
        "## Sin límite: resumen por escenario y variante",
        "",
        "Máx, p95 y mediana sobre las corridas terminadas. Speedup = media geométrica de "
        "seg(F0)/seg(Fk) donde ambas terminaron.",
        "",
        "| escenario | variante | terminadas | timeouts | máx s | p95 s | mediana s | "
        "speedup vs F0 | inválidas |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for e, por_inst in por_esc.items():
        for v in variantes:
            corridas = [vs[v] for vs in por_inst.values() if v in vs]
            ok = [r for r in corridas if r["estado"] in TERMINALES]
            segs = [float(r["segundos"]) for r in ok]
            timeouts = sum(r["estado"] == "timeout" for r in corridas)
            invalidas = sum(r["validez"] in MALAS for r in corridas)
            speedup = _speedup(
                (vs["F0"], vs[v]) for vs in por_inst.values() if v in vs and "F0" in vs
            )
            lineas.append(
                f"| {e} | {v} | {len(ok)}/{len(corridas)} | {timeouts} | "
                + (
                    f"{max(segs):.2f} | {_p95(segs):.2f} | {statistics.median(segs):.2f} | "
                    if segs else "— | — | — | "
                )
                + f"{f'{speedup:.2f}×' if speedup else '—'} | {invalidas} |"
            )

    if con_lim:
        lineas += [
            "",
            "## Calidad bajo límite",
            "",
            f"Mismas corridas con `time_limit` de HiGHS. Equivalente Vercel = límite local × "
            f"{FACTOR_VERCEL:g} (factor CPU medido). Diferencia = Σ P óptimo sin límite − Σ P "
            "obtenido (sin solución ⇒ se pierde todo el puntaje). «Óptimo verificado» = el "
            "solver terminó con status óptimo antes del límite.",
            "",
            "| límite local | ≈ Vercel | variante | escenario | corridas | óptimo verificado | "
            "Σ P = óptimo | dif. máx (pts) | sin solución | mip_gap máx |",
            "|---:|---:|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        grupos = collections.OrderedDict()
        for r in sorted(con_lim, key=lambda r: float(r["time_limit"])):
            for esc in (r["escenario"], "todos"):
                grupos.setdefault((r["time_limit"], r["variante"], esc), []).append(r)
        orden_esc = {e: k for k, e in enumerate(escenarios + ["todos"])}
        orden_var = {v: k for k, v in enumerate(VARIANTES)}
        for (lim, v, esc) in sorted(
            grupos, key=lambda k: (float(k[0]), orden_var[k[1]], orden_esc[k[2]])
        ):
            rs = grupos[lim, v, esc]
            verif = sum(r["estado"] in TERMINALES for r in rs)
            difs = [int(r["dif_puntos"]) for r in rs if r["dif_puntos"] != ""]
            iguales = sum(d == 0 for d in difs)
            sin_sol = sum(r["estado"] in ("limite_sin_solucion", "timeout", "error") for r in rs)
            gaps = [float(r["mip_gap"]) for r in rs if r["mip_gap"] not in ("", "inf", "nan")]
            etiqueta = f"**{esc}**" if esc == "todos" else esc
            lineas.append(
                f"| {float(lim):g} s | ~{float(lim) * FACTOR_VERCEL:.0f} s | {v} | {etiqueta} | "
                f"{len(rs)} | {_pct(verif, len(rs))} | {_pct(iguales, len(rs))} | "
                f"{max(difs) if difs else '—'} | {sin_sol} | "
                f"{f'{max(gaps):.3g}' if gaps else '—'} |"
            )

    ruta_md = os.path.splitext(ruta_csv)[0] + ".md"
    with open(ruta_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return ruta_md


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def _lista_variantes(texto):
    variantes = [v.strip() for v in texto.split(",") if v.strip()]
    for v in variantes:
        if v not in VARIANTES:
            sys.exit(f"Variante desconocida {v!r}; opciones: {', '.join(VARIANTES)}.")
    return variantes


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--instancias", default=None,
                   help='lista explícita "YYYY-MM-DD HH:MM,..." en vez de lentas + azar')
    p.add_argument("--variantes", default=",".join(VARIANTES),
                   help="variantes separadas por coma (F0,F1,F2,F3)")
    p.add_argument("--timeout", type=float, default=None,
                   help=f"segundos por corrida ({TIMEOUT_CARDINALIDAD}; "
                        f"{TIMEOUT_PUNTAJES} con puntajes)")
    p.add_argument("--csv", default=None, help="ruta del CSV (el .md va al lado)")
    p.add_argument("--solo-reporte", action="store_true",
                   help="no resuelve nada: rehace el .md desde el CSV existente")
    p.add_argument("--escenarios-puntaje", nargs="?", const=",".join(ESCENARIOS), default=None,
                   help="modo puntajes; escenarios separados por coma (U,R1,R2)")
    p.add_argument("--fase", choices=("todo", "sin-limite", "limite"), default="todo",
                   help="modo puntajes: qué fase correr (todo)")
    p.add_argument("--limites", default=LIMITES_DEFECTO,
                   help=f"modo puntajes: time_limit en segundos ({LIMITES_DEFECTO})")
    p.add_argument("--variantes-limite", default=None,
                   help="modo puntajes: variantes bajo límite (F0 + la más rápida válida)")
    args = p.parse_args()

    puntajes = args.escenarios_puntaje is not None
    timeout = args.timeout or (TIMEOUT_PUNTAJES if puntajes else TIMEOUT_CARDINALIDAD)
    ruta_csv = args.csv or (CSV_PUNTAJES if puntajes else CSV_DEFECTO)

    if args.solo_reporte:
        reporte = escribir_reporte_puntajes if puntajes else escribir_reporte
        print(f"resumen: {reporte(ruta_csv, timeout)}")
        return

    variantes = _lista_variantes(args.variantes)
    explicitas = parsear_instancias(args.instancias) if args.instancias else None
    cache = Datos()
    inicio = time.perf_counter()

    if not puntajes:
        instancias = (
            [(f, h, "manual") for f, h in explicitas] if explicitas else instancias_por_defecto()
        )
        iniciar_csv(ruta_csv, COLUMNAS)
        total = len(instancias)
        print(f"{total} instancias × {len(variantes)} variantes · timeout={timeout:g}s · "
              f"csv={ruta_csv}", flush=True)
        for i, (fecha, hora, origen) in enumerate(instancias, start=1):
            print(f"{i}/{total} {fecha} {hora} ({origen})", flush=True)
            filas = correr_instancia(fecha, hora, origen, cache, variantes, timeout)
            agregar_filas(ruta_csv, filas)
            malas = [f["variante"] for f in filas if f["validez"] in MALAS]
            if malas:
                print(f"    ¡inválidas!: {', '.join(malas)}", flush=True)
        ruta_md = escribir_reporte(ruta_csv, timeout)
        print(f"Listo en {time.perf_counter() - inicio:.1f}s · resumen: {ruta_md}", flush=True)
        return

    escenarios = [e.strip() for e in args.escenarios_puntaje.split(",") if e.strip()]
    for e in escenarios:
        if e not in ESCENARIOS:
            sys.exit(f"Escenario desconocido {e!r}; opciones: {', '.join(ESCENARIOS)}.")
    limites = [float(x) for x in args.limites.split(",") if x.strip()]

    if args.fase in ("todo", "sin-limite"):
        instancias = (
            [(f, h, "manual") for f, h in explicitas] if explicitas
            else instancias_por_defecto(N_LENTAS_P, N_AZAR_P)
        )
        iniciar_csv(ruta_csv, COLUMNAS_P)
        print(f"Sin límite: {len(instancias)} instancias × {len(escenarios)} escenarios × "
              f"{len(variantes)} variantes · timeout={timeout:g}s · csv={ruta_csv}", flush=True)
        fase_sin_limite(instancias, escenarios, variantes, cache, timeout, ruta_csv)

    if args.fase in ("todo", "limite") and limites:
        variantes_limite = (
            _lista_variantes(args.variantes_limite) if args.variantes_limite else None
        )
        print(f"Bajo límite: time_limit = {', '.join(f'{x:g}' for x in limites)} s", flush=True)
        fase_limite(ruta_csv, escenarios, set(explicitas) if explicitas else None,
                    variantes_limite, limites, cache, timeout)

    ruta_md = escribir_reporte_puntajes(ruta_csv, timeout)
    print(f"Listo en {time.perf_counter() - inicio:.1f}s · resumen: {ruta_md}", flush=True)


if __name__ == "__main__":
    main()
