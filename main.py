"""Punto de entrada por consola del optimizador de recorridos (Orienteering Problem).

La formulación MILP vive en api/optimizador.py (movida sin cambios) y el acceso a datos en
api/datos.py. Esta función conserva su firma y su salida por consola byte a byte; la prueba
tests/test_regresion.py lo verifica contra reports/prueba_main.txt.
"""
from api import datos
from api.config import ID_ENTRADA
from api.optimizador import (
    EntradaSinConexiones,
    SinCandidatos,
    construir_instancia,
    reconstruir_itinerario,
    resolver_op,
)


def resolver_recorrido_disney(
    fecha_visita,
    tiempo_max_minutos,
    id_entrada="0d9296c0-a76c-4578-b0f9-2ff4b4e385b5",
    atracciones_prioritarias=None,
    perfil_filtro=None,
):
    if atracciones_prioritarias is None:
        atracciones_prioritarias = []

    # ==========================================
    # 1. CONEXIÓN A POSTGRESQL Y EXTRACCIÓN
    # ==========================================
    try:
        with datos.cursor() as cur:
            rows_atracciones = datos.cargar_atracciones(fecha_visita, cur)
            rows_conexiones = datos.cargar_conexiones(cur)
    except Exception as e:
        print(f"Error al conectar o consultar PostgreSQL: {e}")
        return

    # ==========================================
    # 2-3. GRAFO PEATONAL Y RED DEL OP
    # ==========================================
    try:
        inst = construir_instancia(
            rows_atracciones,
            rows_conexiones,
            id_entrada=id_entrada,
            perfil_filtro=perfil_filtro,
            prioritarias=atracciones_prioritarias,
        )
    except EntradaSinConexiones as e:
        print(f"Error: El id_entrada '{e.id_entrada}' no tiene conexiones en la base de datos.")
        return
    except SinCandidatos:
        print("No hay atracciones candidatas conectadas para evaluar.")
        return

    # ==========================================
    # 4. FORMULACIÓN EXACTA MILP (SciPy / HiGHS)
    # ==========================================
    salida = resolver_op(inst, tiempo_max_minutos, obligatorias=atracciones_prioritarias)

    # ==========================================
    # 5. RECONSTRUCCIÓN DEL ITINERARIO ÓPTIMO
    # ==========================================
    if not salida.success:
        print(f"No se encontró solución factible: {salida.res.message}")
        return

    pasos = reconstruir_itinerario(inst, salida.res.x)

    print(
        f"\n=== ITINERARIO ÓPTIMO ({fecha_visita}) | Límite: {tiempo_max_minutos} min ==="
    )
    print(f"Punto de Partida: {inst.nombres.get(inst.id_entrada, inst.id_entrada)}")

    tiempo_acumulado = 0
    for paso, info in enumerate(pasos, start=1):
        tiempo_acumulado = info["acumulado_min"]
        print(f"\n{paso}. Ir a: {info['nombre']} ({info['id']})")
        print(f"   - Caminata: {info['caminata_min']} min")
        print(f"   - Fila estimada: {info['espera_min']} min")
        print(f"   - Duración juego: {info['duracion_min']} min")
        print(f"   - Tiempo total acumulado: {tiempo_acumulado} min")

    print("\n" + "=" * 55)
    print(f"Total atracciones disfrutadas: {salida.total_juegos}")
    print(f"Tiempo total utilizado: {tiempo_acumulado} / {tiempo_max_minutos} min")


if __name__ == "__main__":
    resolver_recorrido_disney(
        fecha_visita="2026-11-01",
        tiempo_max_minutos=180,
        id_entrada=ID_ENTRADA,
        atracciones_prioritarias=[],
        perfil_filtro=None,
    )
