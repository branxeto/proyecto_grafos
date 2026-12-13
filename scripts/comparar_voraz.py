"""Compara el OP óptimo (api.planificador.planificar_op, F0 SIN límite de tiempo) contra la
estrategia no optimizada api.heuristica.voraz_razon: desde la posición actual, ir a la
atracción con mayor P_j / t_ij que aún quepa en T_max.

Escenarios (por defecto): las 5 fechas de config.HORARIOS × {09:30, 12:30, 16:00, 19:00} ×
perfiles {por_defecto, joven, grupo_familiar} = 60.

El voraz se alimenta EXACTAMENTE como en el respaldo de planificar_op: candidatas de
candidatas_op_fecha(fecha) con P > 0 (inst_pos), puntajes del perfil y T_max = cierre − hora.
api/ no se modifica: este script solo replica ese preprocesamiento.

Salida: <salida>/comparacion_op_voraz.csv (una fila por escenario) y
<salida>/comparacion_op_voraz.md (tabla + promedios por perfil y global).
% mejora = (puntaje_OP − puntaje_voraz) / puntaje_voraz · 100.

Uso:
  .venv/bin/python scripts/comparar_voraz.py --workers 2 | tee reports/comparacion_op_voraz.log
  .venv/bin/python scripts/comparar_voraz.py --escenarios "2026-11-02 12:30 joven" --salida /tmp/x
"""
import argparse
import csv
import datetime
import multiprocessing
import os
import statistics
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from api import config, datos, perfiles  # noqa: E402
from api.candidatas import candidatas_op_fecha  # noqa: E402
from api.formulaciones import nada_cabe  # noqa: E402
from api.heuristica import voraz_razon  # noqa: E402
from api.optimizador import construir_instancia  # noqa: E402
from api.planificador import hm, planificar_op  # noqa: E402

HORAS = ("09:30", "12:30", "16:00", "19:00")
PERFILES = ("por_defecto", "joven", "grupo_familiar")
SALIDA_DEFECTO = os.path.join(RAIZ, "reports")
NOMBRE = "comparacion_op_voraz"

COLUMNAS = [
    "fecha", "hora", "perfil", "t_max", "n_candidatas",
    "puntaje_op", "puntaje_voraz", "mejora_pct",
    "visitadas_op", "visitadas_voraz", "minutos_op", "minutos_voraz",
    "calculo_ms_op", "metodo_op", "estado_op",
]


# ---------------------------------------------------------------------------
# Escenarios
# ---------------------------------------------------------------------------
def escenarios(fechas=None, horas=HORAS, perfiles_=PERFILES):
    fechas = sorted(config.HORARIOS) if fechas is None else fechas
    return [(f, h, p) for f in fechas for h in horas for p in perfiles_]


def parsear_escenarios(texto):
    """"fecha hora perfil, fecha hora perfil, ..." → [(fecha, hora, perfil)]."""
    resultado = []
    for parte in texto.split(","):
        campos = parte.split()
        if not campos:
            continue
        if len(campos) != 3:
            sys.exit(f"Escenario mal formado: {parte!r} (se espera 'YYYY-MM-DD HH:MM perfil').")
        fecha, hora, perfil = campos
        if fecha not in config.HORARIOS:
            sys.exit(f"Fecha sin horario oficial: {fecha!r}.")
        if perfil not in perfiles.PERFILES:
            sys.exit(f"Perfil desconocido: {perfil!r}. Opciones: {list(perfiles.PERFILES)}.")
        resultado.append((fecha, hora, perfil))
    return resultado


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def resolver_voraz(fecha, hora, perfil):
    """Ruta voraz con el mismo preprocesamiento que planificar_op.
    Devuelve {puntaje, visitadas, minutos, t_max}."""
    t_max = hm(config.HORARIOS[fecha][1]) - hm(hora)
    puntajes_todos = perfiles.combinar(perfil)
    with datos.cursor() as cur:
        rows = datos.cargar_atracciones(fecha, cur)
        conexiones = datos.cargar_conexiones(cur)
        ids, _excluidas = candidatas_op_fecha(fecha, cur)
    puntajes_fecha = {i: puntajes_todos[i] for i in ids}
    positivas = [i for i in ids if puntajes_fecha[i] > 0]
    pasos = []
    if positivas:
        inst_pos = construir_instancia(rows, conexiones, candidatos=positivas, prioritarias=())
        if not nada_cabe(inst_pos, t_max):
            pasos = voraz_razon(inst_pos, puntajes_fecha, t_max)
    return {
        "puntaje": sum(puntajes_fecha[p["id"]] for p in pasos),
        "visitadas": len(pasos),
        "minutos": pasos[-1]["acumulado_min"] if pasos else 0,
        "t_max": t_max,
    }


def mejora_pct(puntaje_op, puntaje_voraz):
    if puntaje_voraz == 0:
        return None if puntaje_op == 0 else float("inf")
    return 100.0 * (puntaje_op - puntaje_voraz) / puntaje_voraz


def comparar(escenario):
    """Fila del CSV para (fecha, hora, perfil)."""
    fecha, hora, perfil = escenario
    op = planificar_op(fecha, hora, perfil=perfil, time_limit=None)
    vz = resolver_voraz(fecha, hora, perfil)
    mejora = mejora_pct(op["puntaje_total"], vz["puntaje"])
    return {
        "fecha": fecha,
        "hora": hora,
        "perfil": perfil,
        "t_max": op["t_max_min"] if op["t_max_min"] is not None else vz["t_max"],
        "n_candidatas": op["n_candidatas"],
        "puntaje_op": op["puntaje_total"],
        "puntaje_voraz": vz["puntaje"],
        "mejora_pct": None if mejora is None else round(mejora, 2),
        "visitadas_op": op["n_visitadas"],
        "visitadas_voraz": vz["visitadas"],
        "minutos_op": op["tiempo_total_min"],
        "minutos_voraz": vz["minutos"],
        "calculo_ms_op": op["calculo_ms"],
        "metodo_op": op["metodo"],
        "estado_op": op["estado"],
    }


# ---------------------------------------------------------------------------
# Reportes
# ---------------------------------------------------------------------------
def escribir_csv(filas, ruta):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        for fila in filas:
            w.writerow({k: "" if fila[k] is None else fila[k] for k in COLUMNAS})


def _prom(valores):
    valores = [v for v in valores if v is not None and v != float("inf")]
    return statistics.mean(valores) if valores else None


def _fmt(v, dec=1):
    if v is None:
        return "—"
    if v == float("inf"):
        return "∞"
    return f"{v:.{dec}f}" if isinstance(v, float) else str(v)


def resumen(filas):
    """[(etiqueta, dict de promedios)] por perfil (en orden de aparición) y global."""
    grupos = {}
    for fila in filas:
        grupos.setdefault(fila["perfil"], []).append(fila)
    grupos["Global"] = filas
    salida = []
    for etiqueta, fs in grupos.items():
        salida.append((etiqueta, {
            "n": len(fs),
            "puntaje_op": _prom([f["puntaje_op"] for f in fs]),
            "puntaje_voraz": _prom([f["puntaje_voraz"] for f in fs]),
            "mejora_pct": _prom([f["mejora_pct"] for f in fs]),
            "visitadas_op": _prom([f["visitadas_op"] for f in fs]),
            "visitadas_voraz": _prom([f["visitadas_voraz"] for f in fs]),
            "minutos_op": _prom([f["minutos_op"] for f in fs]),
            "minutos_voraz": _prom([f["minutos_voraz"] for f in fs]),
            "calculo_ms_op": _prom([f["calculo_ms_op"] for f in fs]),
            "op_mejor": sum(f["puntaje_op"] > f["puntaje_voraz"] for f in fs),
            "empates": sum(f["puntaje_op"] == f["puntaje_voraz"] for f in fs),
        }))
    return salida


def escribir_md(filas, ruta, segundos):
    violaciones = [f for f in filas if f["puntaje_op"] < f["puntaje_voraz"]]
    no_optimos = [f for f in filas if f["metodo_op"] not in ("milp", None)]
    lineas = [
        "# Comparación OP óptimo vs. estrategia voraz",
        "",
        f"Generado: {datetime.datetime.now().isoformat(timespec='seconds')} · "
        f"{len(filas)} escenarios · {segundos:.1f} s de pared.",
        "",
        "- **OP**: `planificar_op` (F0, sin límite de tiempo).",
        "- **Voraz**: `api.heuristica.voraz_razon` — desde la posición actual, ir a la atracción "
        "con mayor P_j / t_ij que aún quepa en T_max (t_ij = caminata + espera + duración).",
        "- Mismas candidatas (P > 0), puntajes y T_max = cierre − hora de inicio en ambos.",
        "- % mejora = (P_OP − P_voraz) / P_voraz · 100; en los promedios, media de los % por "
        "escenario.",
        "",
        f"**Comprobación P_OP ≥ P_voraz:** "
        + ("se cumple en todos los escenarios." if not violaciones
           else f"FALLA en {len(violaciones)} escenario(s).")
        + (f" **Atención:** {len(no_optimos)} escenario(s) sin óptimo verificado."
           if no_optimos else ""),
        "",
        "## Promedios",
        "",
        "| Grupo | n | Puntaje OP | Puntaje voraz | % mejora | Visitadas OP | Visitadas voraz "
        "| Min. OP | Min. voraz | calculo_ms OP | OP > voraz | Empates |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for etiqueta, r in resumen(filas):
        nombre = f"**{etiqueta}**" if etiqueta == "Global" else f"`{etiqueta}`"
        lineas.append(
            f"| {nombre} | {r['n']} | {_fmt(r['puntaje_op'])} | {_fmt(r['puntaje_voraz'])} "
            f"| {_fmt(r['mejora_pct'], 2)} | {_fmt(r['visitadas_op'])} "
            f"| {_fmt(r['visitadas_voraz'])} | {_fmt(r['minutos_op'])} "
            f"| {_fmt(r['minutos_voraz'])} | {_fmt(r['calculo_ms_op'], 0)} "
            f"| {r['op_mejor']} | {r['empates']} |"
        )
    lineas += [
        "",
        "## Detalle por escenario",
        "",
        "| Fecha | Hora | Perfil | T_max | Puntaje OP | Puntaje voraz | % mejora "
        "| Visitadas OP/voraz | Min. OP/voraz | calculo_ms OP | Método |",
        "|---|---|---|--:|--:|--:|--:|--:|--:|--:|---|",
    ]
    for f in filas:
        lineas.append(
            f"| {f['fecha']} | {f['hora']} | `{f['perfil']}` | {f['t_max']} "
            f"| {f['puntaje_op']} | {f['puntaje_voraz']} | {_fmt(f['mejora_pct'], 2)} "
            f"| {f['visitadas_op']}/{f['visitadas_voraz']} "
            f"| {f['minutos_op']}/{f['minutos_voraz']} | {f['calculo_ms_op']} "
            f"| {f['metodo_op'] or '—'} |"
        )
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas) + "\n")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--escenarios", help='"fecha hora perfil, ..." (por defecto, los 60)')
    ap.add_argument("--salida", default=SALIDA_DEFECTO, help="directorio de los reportes")
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args(argv)

    lista = parsear_escenarios(args.escenarios) if args.escenarios else escenarios()
    os.makedirs(args.salida, exist_ok=True)
    print(f"{len(lista)} escenarios · workers={args.workers} · salida={args.salida}", flush=True)

    inicio = time.perf_counter()
    filas = []
    if args.workers > 1:
        with multiprocessing.Pool(args.workers) as pool:
            iterador = pool.imap_unordered(comparar, lista)
            for i, fila in enumerate(iterador, start=1):
                filas.append(fila)
                _log(i, len(lista), fila)
    else:
        for i, esc in enumerate(lista, start=1):
            fila = comparar(esc)
            filas.append(fila)
            _log(i, len(lista), fila)
    segundos = time.perf_counter() - inicio

    orden = {esc: k for k, esc in enumerate(lista)}
    filas.sort(key=lambda f: orden[(f["fecha"], f["hora"], f["perfil"])])
    escribir_csv(filas, os.path.join(args.salida, f"{NOMBRE}.csv"))
    escribir_md(filas, os.path.join(args.salida, f"{NOMBRE}.md"), segundos)

    violaciones = [f for f in filas if f["puntaje_op"] < f["puntaje_voraz"]]
    print(f"Listo en {segundos:.1f} s. Violaciones P_OP < P_voraz: {len(violaciones)}.")
    return 1 if violaciones else 0


def _log(i, n, f):
    print(
        f"{i}/{n} {f['fecha']} {f['hora']} {f['perfil']} T_max={f['t_max']} "
        f"OP={f['puntaje_op']} ({f['metodo_op']}, {f['calculo_ms_op']} ms) "
        f"voraz={f['puntaje_voraz']} mejora={_fmt(f['mejora_pct'], 2)}%",
        flush=True,
    )


if __name__ == "__main__":
    sys.exit(main())
