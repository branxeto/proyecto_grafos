\c parque_atracciones
-- =============================================================================
-- 03-correccion-conexiones.sql
-- Corrección de datos del grafo peatonal (no del modelo).
--
-- Problema: en conexiones_manuales (scrapper.cpp), Mickey’s PhilharMagic está
-- conectado solo con Dumbo y Peter Pan's Flight (Fantasyland), pero su ubicación
-- (API y OSM) está en Discoveryland. Resultado: dos aristas de ~385 m y ~428 m
-- (5 min) que cruzan el parque, y d_walk sobreestimado hacia Discoveryland.
--
-- Corrección:
--   ELIMINAR  Dumbo the Flying Elephant  — Mickey’s PhilharMagic
--   ELIMINAR  Peter Pan's Flight         — Mickey’s PhilharMagic
--   AGREGAR   Dumbo the Flying Elephant  — Peter Pan's Flight   (vecinos reales, ~52 m;
--             conserva la conexión directa que antes pasaba por Mickey)
--   AGREGAR   Mickey’s PhilharMagic      — Star Tours: The Adventures Continue*  (~82 m)
--   AGREGAR   Mickey’s PhilharMagic      — Les Mystères du Nautilus              (~116 m)
--
-- tiempo_recorrer se calcula con la MISMA regla de scrapper.cpp:
--   max(1, round(haversine_m / 80))   (80 m/min, R = 6 371 000 m)
-- Las nuevas aristas se insertan ida y vuelta (2 filas por arista).
-- Idempotente: puede ejecutarse más de una vez sin duplicar filas.
-- =============================================================================
\set ON_ERROR_STOP on
BEGIN;

CREATE TEMP TABLE _nodos ON COMMIT DROP AS
SELECT DISTINCT a.id, a.nombre, a.latitud, a.longitud
FROM atracciones a
JOIN conexiones_parques c ON c.atraccion_1_id = a.id;

CREATE TEMP TABLE _eliminar (a TEXT, b TEXT) ON COMMIT DROP;
INSERT INTO _eliminar VALUES
  ('Dumbo the Flying Elephant', 'Mickey’s PhilharMagic'),
  ('Peter Pan''s Flight',       'Mickey’s PhilharMagic');

CREATE TEMP TABLE _agregar (a TEXT, b TEXT) ON COMMIT DROP;
INSERT INTO _agregar VALUES
  ('Dumbo the Flying Elephant', 'Peter Pan''s Flight'),
  ('Mickey’s PhilharMagic',     'Star Tours: The Adventures Continue*'),
  ('Mickey’s PhilharMagic',     'Les Mystères du Nautilus');

-- Precondición: cada nombre referenciado corresponde a exactamente 1 nodo del grafo
DO $$
DECLARE r RECORD; n INT;
BEGIN
  FOR r IN SELECT a AS nombre FROM _eliminar UNION SELECT b FROM _eliminar
           UNION SELECT a FROM _agregar UNION SELECT b FROM _agregar LOOP
    SELECT count(*) INTO n FROM _nodos WHERE nombre = r.nombre;
    IF n <> 1 THEN
      RAISE EXCEPTION '03: "%" coincide con % nodos del grafo (se esperaba 1)', r.nombre, n;
    END IF;
  END LOOP;
END $$;

-- 1) Eliminar aristas erróneas (todas sus filas, en ambos sentidos)
DELETE FROM conexiones_parques c
USING _eliminar e, _nodos x, _nodos y
WHERE x.nombre = e.a AND y.nombre = e.b
  AND (   (c.atraccion_1_id = x.id AND c.atraccion_2_id = y.id)
       OR (c.atraccion_1_id = y.id AND c.atraccion_2_id = x.id));

-- 2) Agregar aristas corregidas (ida y vuelta), sin duplicar
WITH pares AS (
  SELECT x.id AS u, y.id AS v,
         GREATEST(1, ROUND((
           2 * 6371000 * ASIN(SQRT(
               POWER(SIN(RADIANS(y.latitud  - x.latitud ) / 2), 2)
             + COS(RADIANS(x.latitud)) * COS(RADIANS(y.latitud))
             * POWER(SIN(RADIANS(y.longitud - x.longitud) / 2), 2)))
           / 80.0)::NUMERIC))::INT AS t
  FROM _agregar g
  JOIN _nodos x ON x.nombre = g.a
  JOIN _nodos y ON y.nombre = g.b
), dirigidos AS (
  SELECT u, v, t FROM pares
  UNION ALL
  SELECT v, u, t FROM pares
)
INSERT INTO conexiones_parques (atraccion_1_id, atraccion_2_id, tiempo_recorrer)
SELECT d.u, d.v, d.t
FROM dirigidos d
WHERE NOT EXISTS (SELECT 1 FROM conexiones_parques c
                  WHERE c.atraccion_1_id = d.u AND c.atraccion_2_id = d.v);

-- Postcondición: 37 nodos, 39 aristas no dirigidas, ninguna arista >= 5 min
DO $$
DECLARE n_nodos INT; n_aristas INT; n_largas INT;
BEGIN
  SELECT count(DISTINCT atraccion_1_id) INTO n_nodos FROM conexiones_parques;
  SELECT count(DISTINCT LEAST(atraccion_1_id, atraccion_2_id) || '|' ||
                        GREATEST(atraccion_1_id, atraccion_2_id))
    INTO n_aristas FROM conexiones_parques;
  SELECT count(*) INTO n_largas FROM conexiones_parques WHERE tiempo_recorrer >= 5;
  IF n_nodos <> 37 OR n_aristas <> 39 OR n_largas <> 0 THEN
    RAISE EXCEPTION '03: postcondición fallida (nodos=%, aristas=%, aristas>=5min=%)',
                    n_nodos, n_aristas, n_largas;
  END IF;
  RAISE NOTICE '03: OK (nodos=%, aristas=%)', n_nodos, n_aristas;
END $$;

COMMIT;
