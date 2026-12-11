"""Perfiles de visitante y puntajes P_i ∈ [0, 10] por atracción para el OP con puntajes.

CATEGORIAS clasifica las 32 candidatas posibles del OP libre (31 por fecha + Les Voyages de
Pinocchio, que solo tiene dato de espera el 2026-11-01) en "infantil", "familiar" o
"adrenalina". Clasificación revisada con el equipo (Fase 3a).

PERFILES es una TRADUCCIÓN NUMÉRICA de la Tabla 1 del informe (perfiles de usuario), que es
cualitativa: cada perfil asigna un puntaje entero 0–10 a cada categoría. Los valores son un
SUPUESTO de modelación ajustable con el equipo; ninguno es 0, así que ningún perfil excluye
por sí solo una categoría (el usuario sí puede poner 0 a una atracción concreta).

Funciones:
  - puntajes_base(perfil) → {id: int} sobre las 32 candidatas (sin BD).
  - combinar(perfil, puntajes) → base sobrescrita por `puntajes`, validada (sin BD).
  - puntajes_perfil(perfil, fecha) → base restringida a candidatas_op_fecha(fecha).
"""
from api.candidatas import candidatas_op_fecha

PUNTAJE_MIN, PUNTAJE_MAX = 0, 10
PERFIL_DEFECTO = "por_defecto"
TIPOS_CATEGORIA = ("infantil", "familiar", "adrenalina")

CATEGORIAS = {
    # Main Street U.S.A.
    "6bb88973-80d0-45cf-bffe-433f1c551362": "familiar",  # Horse-Drawn Streetcars
    "d6c61231-8f9b-40fa-943a-fe1454e185e7": "familiar",  # Main Street Vehicles
    # Frontierland
    "852d957c-382e-4afb-bb74-70c9a79055df": "adrenalina",  # Big Thunder Mountain
    "14f756d6-d6fa-4200-8b41-db84ba294fa6": "familiar",  # Phantom Manor
    "323bec06-fef7-4a60-989d-e3fcf9d3db7e": "familiar",  # Thunder Mesa Riverboat Landing
    "bcbd2214-0f75-4cae-8cff-087adf621330": "familiar",  # Rustler Roundup Shootin' Gallery
    "03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79": "infantil",  # Frontierland Playground
    # Adventureland
    "5d0ce227-7ad0-4402-a95b-6cf56f25a8ec": "adrenalina",  # Indiana Jones™ and the Temple of Peril
    "0d822af0-bf02-47a7-bc29-672d2fa4f7ab": "familiar",  # Pirates of the Caribbean
    "2aa73e46-8dcf-4201-b334-db31e6e6ca06": "infantil",  # Pirates' Beach
    "63dfcdab-86c2-4185-99b1-5a353d81bb52": "familiar",  # Adventure Isle
    "7e426533-7727-47e5-8c8e-0dcd46198e57": "familiar",  # La Cabane des Robinson
    "07782089-5e83-4bee-8a39-735818551844": "familiar",  # Le Passage Enchanté d'Aladdin
    # Fantasyland
    "38bafc85-cb48-488e-aa68-3e2d01ae6a10": "familiar",  # La Galerie de la Belle au Bois Dormant
    "83fa9e7f-4a25-4bee-8e61-4fb8c59cd350": "familiar",  # La Tanière du Dragon
    "ced30c44-9b79-45de-a8c9-6347298756c1": "infantil",  # Le Carrousel de Lancelot
    "8ed1472a-4d2e-47f1-b848-353de0bc3670": "infantil",  # Blanche-Neige et les Sept Nains®
    "594dabd8-ddc1-4835-aafa-f654e10ed2db": "infantil",  # Les Voyages de Pinocchio
    "7c5b2c2d-1082-4e5c-b155-dc492db16e6e": "familiar",  # Peter Pan's Flight
    "46406e4a-4a02-4d30-89bc-ef1ed63c1ff9": "infantil",  # Dumbo the Flying Elephant
    "252b9b03-f770-4979-b3b2-f4ffecc3894d": "familiar",  # Alice's Curious Labyrinth
    "bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de": "familiar",  # Mad Hatter's Tea Cups
    "7ff5d512-aed5-479a-8b3d-9bd1efb4177b": "infantil",  # Casey Jr. – le Petit Train du Cirque
    "9056906c-0030-4951-be5e-44ac1f273491": "infantil",  # Le Pays des Contes de Fées
    "ce87a0fe-c644-475e-abb6-9727e05cebff": "familiar",  # "it's a small world"
    # Discoveryland
    "ddca340c-7ba1-4f23-89eb-0d3d52c84bda": "adrenalina",  # Star Wars Hyperspace Mountain
    "03992704-698d-474b-a721-a5ac3498edb9": "familiar",  # Buzz Lightyear Laser Blast
    "f0525c25-4ea2-49b7-aab5-150b27658fb6": "infantil",  # Orbitron®
    "d8d9f62a-9fa3-4aae-a568-4225afc35924": "familiar",  # Les Mystères du Nautilus
    "5d10b8b2-7d34-4794-8857-76688e5864bc": "adrenalina",  # Star Tours: The Adventures Continue*
    "3a1cd3f7-9c42-4f9b-90fa-dab7ba113862": "familiar",  # Autopia, presented by Avis
    "a970c245-4924-48bd-bced-efc14850b116": "familiar",  # Mickey’s PhilharMagic
}

# perfil → (nombre para mostrar, {categoría: puntaje}). Orden = orden de presentación.
PERFILES = {
    "por_defecto": {
        "nombre": "Por defecto",
        "puntajes": {"infantil": 5, "familiar": 5, "adrenalina": 5},
    },
    "nino_adolescente": {
        "nombre": "Niño / adolescente",
        "puntajes": {"infantil": 9, "familiar": 8, "adrenalina": 4},
    },
    "joven": {
        "nombre": "Joven",
        "puntajes": {"infantil": 2, "familiar": 5, "adrenalina": 10},
    },
    "grupo_familiar": {
        "nombre": "Grupo familiar",
        "puntajes": {"infantil": 8, "familiar": 9, "adrenalina": 3},
    },
    "grupo_amigos": {
        "nombre": "Grupo de amigos",
        "puntajes": {"infantil": 2, "familiar": 7, "adrenalina": 9},
    },
}


def es_puntaje_valido(p):
    """Entero (no bool) en [PUNTAJE_MIN, PUNTAJE_MAX]."""
    return isinstance(p, int) and not isinstance(p, bool) and PUNTAJE_MIN <= p <= PUNTAJE_MAX


def puntajes_base(perfil=None):
    """{id: puntaje} del perfil (None ⇒ "por_defecto") sobre las 32 candidatas."""
    perfil = PERFIL_DEFECTO if perfil is None else perfil
    if perfil not in PERFILES:
        raise ValueError(f"Perfil desconocido: {perfil!r}. Opciones: {list(PERFILES)}.")
    por_categoria = PERFILES[perfil]["puntajes"]
    return {id_: por_categoria[cat] for id_, cat in CATEGORIAS.items()}


def combinar(perfil=None, puntajes=None):
    """Puntajes del perfil sobrescritos por `puntajes` ({id: int}). Lanza ValueError si un id
    no es candidata conocida o si un valor no es entero en [0, 10] (bool y 2.5 incluidos)."""
    resultado = puntajes_base(perfil)
    if puntajes is None:
        return resultado
    if not isinstance(puntajes, dict):
        raise ValueError("puntajes debe ser un objeto {id: entero 0–10}.")
    desconocidos = [i for i in puntajes if i not in CATEGORIAS]
    if desconocidos:
        raise ValueError(f"Ids que no son atracciones candidatas: {desconocidos}.")
    invalidos = {i: p for i, p in puntajes.items() if not es_puntaje_valido(p)}
    if invalidos:
        raise ValueError(
            f"Puntajes inválidos (se esperan enteros {PUNTAJE_MIN}–{PUNTAJE_MAX}): {invalidos}."
        )
    resultado.update(puntajes)
    return resultado


def puntajes_perfil(perfil, fecha, cur=None):
    """{id: puntaje} del perfil para las candidatas de `fecha` (consulta la BD)."""
    base = puntajes_base(perfil)
    ids, _excluidas = candidatas_op_fecha(fecha, cur)
    return {i: base[i] for i in ids}
