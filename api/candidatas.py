"""Candidatas del OP libre: qué nodos puede elegir el MILP cuando nadie fija la selección.

Regla (PREPROCESAMIENTO, no toca el modelo de api/optimizador.py):
  - fuera la entrada y las estaciones del Disneyland Railroad (motivo "estacion");
  - fuera las atracciones sin fila en tiempos_espera para esa fecha (motivo
    "sin_dato_espera"): QUERY_ATRACCIONES las trae con COALESCE(..., 0) y el MILP las vería
    como «0 minutos de fila», lo que las haría artificialmente atractivas.

El orden de `ids` es el de rows_atracciones (se filtra, no se reordena): ese orden fija el
de `juegos_candidatos` y con él los índices de las variables del MILP.
"""
from api import config, datos


def tipo_nodo(id_nodo, nombre):
    """'entrada' | 'estacion' | 'atraccion' (campo `tipo` de GET /api/park)."""
    if id_nodo == config.ID_ENTRADA:
        return "entrada"
    if "Disneyland Railroad" in nombre:
        return "estacion"
    return "atraccion"


def candidatas_op(rows_atracciones, ids_con_espera):
    """Filtra las filas (id, nombre, entityType, espera) de cargar_atracciones.

    Devuelve (ids, excluidas): `ids` en el orden de las filas y `excluidas` como lista de
    {"id", "nombre", "motivo"}, también en ese orden. Función pura: no consulta la BD.
    """
    ids = []
    excluidas = []
    for id_atr, nombre, _tipo, _espera in rows_atracciones:
        if tipo_nodo(id_atr, nombre) != "atraccion":
            excluidas.append({"id": id_atr, "nombre": nombre, "motivo": "estacion"})
        elif id_atr not in ids_con_espera:
            excluidas.append({"id": id_atr, "nombre": nombre, "motivo": "sin_dato_espera"})
        else:
            ids.append(id_atr)
    return ids, excluidas


def candidatas_op_fecha(fecha, cur=None):
    """candidatas_op con las filas y las esperas de `fecha` leídas de la BD."""
    with datos.cursor(cur) as cur_:
        rows = datos.cargar_atracciones(fecha, cur_)
        con_espera = datos.ids_con_espera(fecha, cur_)
    return candidatas_op(rows, con_espera)
