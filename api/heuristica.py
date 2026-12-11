"""Heurística voraz para el OP con puntajes: respaldo cuando el MILP no entrega ninguna
solución dentro de `time_limit`. La respuesta se marca como aproximada (metodo "voraz").

Regla (razón puntaje / costo): desde el nodo actual i, ir a la candidata j no visitada con
P_j > 0 que aún quepa (acumulado + t[i,j] ≤ T_max) y mayor P_j / t[i,j], donde
t[i,j] = caminata + espera_j + duración (el mismo costo de arco del MILP). Se detiene cuando
ninguna cabe. Empates: gana la primera en el orden de `juegos_candidatos`.

La ruta resultante es factible para el MILP (mismos arcos y costos; termina en FIN_VIRTUAL
con costo 0), así que su Σ P es una cota INFERIOR del óptimo.
"""
from api.config import DURACION_ESTANDAR_JUEGO


def voraz_razon(inst, puntajes, T_max):
    """Devuelve los pasos en el formato de reconstruir_itinerario:
    {id, nombre, desde_id, caminata_min, espera_min, duracion_min, acumulado_min}."""
    pendientes = [j for j in inst.juegos_candidatos if puntajes.get(j, 0) > 0]
    actual = inst.id_entrada
    acumulado = 0
    pasos = []

    while pendientes:
        mejor = None
        mejor_razon = -1.0
        for j in pendientes:
            costo = inst.t.get((actual, j))
            if costo is None or acumulado + costo > T_max:
                continue
            razon = puntajes[j] / costo
            if razon > mejor_razon:
                mejor, mejor_razon = j, razon
        if mejor is None:
            break

        caminata = inst.dist_caminata[actual][mejor]
        espera = inst.tiempos_espera.get(mejor, 0)
        acumulado += inst.t[actual, mejor]
        pasos.append(
            {
                "id": mejor,
                "nombre": inst.nombres.get(mejor, mejor),
                "desde_id": actual,
                "caminata_min": caminata,
                "espera_min": espera,
                "duracion_min": DURACION_ESTANDAR_JUEGO,
                "acumulado_min": acumulado,
            }
        )
        pendientes.remove(mejor)
        actual = mejor

    return pasos
