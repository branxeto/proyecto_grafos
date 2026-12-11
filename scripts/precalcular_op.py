"""Precalcula offline el OP del perfil "por_defecto" (todos los puntajes en 5, el caso más
difícil) con F0 SIN time_limit, para que POST /api/route lo sirva sin resolver en vivo.

Grilla: cada fecha de config.HORARIOS, horas de inicio desde la apertura hasta cierre − 5 min,
cada 5 min (702 instancias). Salida: <salida>/op_por_defecto_<fecha>.json con
    {"version": 1, "generado": ISO, "paso_min": 5, "resultados": {"HH:MM": respuesta}}
donde `respuesta` es exactamente lo que devuelve api.planificador.planificar_op.

Reanudable: salta las claves que ya están en el JSON y guarda de forma atómica
(archivo temporal + os.replace) cada 5 resultados y al terminar o interrumpir.

Uso:
  .venv/bin/python scripts/precalcular_op.py --workers 4 | tee reports/precalculo_op.log
  .venv/bin/python scripts/precalcular_op.py --fechas 2026-11-02 --salida /ruta/tmp
  .venv/bin/python scripts/precalcular_op.py --instancias "2026-11-02 20:50,2026-11-02 20:55"
"""
import argparse
import datetime
import json
import multiprocessing
import os
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from api import config  # noqa: E402
from api.planificador import a_hora, hm, planificar_op  # noqa: E402

PERFIL = "por_defecto"
PASO_MIN = 5
VERSION = 1
ESCRITURA_CADA = 5


# ---------------------------------------------------------------------------
# Instancias
# ---------------------------------------------------------------------------
def horas_validas(fecha):
    apertura, cierre = config.HORARIOS[fecha]
    return [a_hora(m) for m in range(hm(apertura), hm(cierre) - PASO_MIN + 1, PASO_MIN)]


def grilla(fechas):
    return [(fecha, hora) for fecha in fechas for hora in horas_validas(fecha)]


def validar_fecha(fecha):
    if fecha not in config.HORARIOS:
        sys.exit(f"Fecha sin horario oficial: {fecha!r}. Disponibles: {sorted(config.HORARIOS)}.")


def parsear_instancias(texto):
    instancias = []
    for parte in texto.split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            fecha, hora = parte.split()
            hora = a_hora(hm(hora))
        except ValueError:
            sys.exit(f"Instancia inválida {parte!r}: se espera 'YYYY-MM-DD HH:MM'.")
        validar_fecha(fecha)
        if hora not in horas_validas(fecha):
            sys.exit(
                f"{fecha} {hora} no está en la grilla (múltiplos de {PASO_MIN} min desde la "
                "apertura hasta cierre − 5): la API nunca la buscaría."
            )
        instancias.append((fecha, hora))
    return instancias


# ---------------------------------------------------------------------------
# Archivos
# ---------------------------------------------------------------------------
def ruta_archivo(salida, fecha):
    return os.path.join(salida, f"op_por_defecto_{fecha}.json")


def cargar(ruta):
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            doc = json.load(f)
        if doc.get("version") != VERSION or doc.get("paso_min") != PASO_MIN:
            sys.exit(f"{ruta}: versión o paso incompatibles; muévelo antes de continuar.")
        return doc
    return {"version": VERSION, "generado": None, "paso_min": PASO_MIN, "resultados": {}}


def escribir_atomico(ruta, doc):
    doc["generado"] = datetime.datetime.now().isoformat(timespec="seconds")
    doc["resultados"] = dict(sorted(doc["resultados"].items()))
    temporal = ruta + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporal, ruta)


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def resolver(instancia):
    fecha, hora = instancia
    inicio = time.perf_counter()
    respuesta = planificar_op(fecha, hora, perfil=PERFIL, time_limit=None)
    return fecha, hora, respuesta, time.perf_counter() - inicio


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--workers", type=int, default=1, help="procesos en paralelo (1)")
    p.add_argument("--fechas", default=None, help="fechas separadas por coma (default: todas)")
    p.add_argument("--instancias", default=None,
                   help='lista explícita "YYYY-MM-DD HH:MM,..." en vez de la grilla')
    p.add_argument("--salida", default=config.DIR_PRECALCULO,
                   help="directorio de salida (default: data/precalculo)")
    args = p.parse_args()
    if args.workers < 1:
        sys.exit("--workers debe ser ≥ 1.")

    if args.instancias:
        instancias = parsear_instancias(args.instancias)
    else:
        fechas = sorted(config.HORARIOS)
        if args.fechas:
            fechas = [f.strip() for f in args.fechas.split(",") if f.strip()]
            for f in fechas:
                validar_fecha(f)
        instancias = grilla(fechas)

    os.makedirs(args.salida, exist_ok=True)
    docs = {f: cargar(ruta_archivo(args.salida, f)) for f in sorted({f for f, _ in instancias})}
    pendientes = [(f, h) for f, h in instancias if h not in docs[f]["resultados"]]
    print(
        f"{len(instancias)} instancias · {len(instancias) - len(pendientes)} ya calculadas · "
        f"{len(pendientes)} pendientes · workers={args.workers} · salida={args.salida}",
        flush=True,
    )
    if not pendientes:
        return

    sucias = set()

    def guardar():
        for f in sorted(sucias):
            escribir_atomico(ruta_archivo(args.salida, f), docs[f])
        sucias.clear()

    inicio = time.perf_counter()
    pool = multiprocessing.Pool(args.workers) if args.workers > 1 else None
    resultados = pool.imap_unordered(resolver, pendientes) if pool else map(resolver, pendientes)
    hechas = 0
    try:
        for fecha, hora, respuesta, segundos in resultados:
            docs[fecha]["resultados"][hora] = respuesta
            sucias.add(fecha)
            hechas += 1
            print(
                f"{hechas}/{len(pendientes)} {fecha} {hora} {respuesta['estado']} "
                f"metodo={respuesta['metodo']} puntaje={respuesta['puntaje_total']} "
                f"visitadas={respuesta['n_visitadas']} {segundos:.2f}s",
                flush=True,
            )
            if hechas % ESCRITURA_CADA == 0:
                guardar()
    finally:
        guardar()
        if pool:
            pool.terminate()
            pool.join()
    print(f"Listo: {hechas} nuevas en {time.perf_counter() - inicio:.1f}s", flush=True)


if __name__ == "__main__":
    main()
