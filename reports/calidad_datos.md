# Reporte de calidad de datos

Generado: 2026-11-06
## 1. Conteos generales
- `tiempos_espera`: **188** filas.
- Atracciones (todas las `entityType = ATTRACTION` de la API): **38**.
- Filas en `conexiones_parques`: **150** (esperado 150).

Explicación de las 150 filas: 39 aristas no dirigidas en total = 36 originales de `conexiones_manuales` en `scrapper.cpp` (cada una con 4 filas: el par se declara en ambos sentidos × cada declaración inserta ida y vuelta → 36 × 4 = 144 filas) + 3 agregadas por `db/03-correccion-conexiones.sql` (cada una con 2 filas: ida y vuelta → 3 × 2 = 6 filas) = 150 filas. Ver sección 8.

## 2. Nodos del grafo y nodo de entrada
- Nodos distintos en `conexiones_parques`: **37** (esperado 37).
- Id de entrada `0d9296c0-a76c-4578-b0f9-2ff4b4e385b5` → nombre en BD: "Disneyland Railroad Main Street Station" ✅
- El id de entrada **tiene conexiones** en el grafo. ✅

## 3. Atracciones fuera del grafo
Atracciones devueltas por la API (`entityType = ATTRACTION`) que no aparecen en ninguna fila de `conexiones_parques` (esperado: exactamente 1).

| id | nombre | latitud | longitud |
|---|---|---|---|
| a5afa85c-ee58-4f47-8626-fa4057e7d266 | Disneyland Railroad Main Street Station | 48.870814 | 2.77909 |

Total fuera del grafo: **1** ✅

## 4. Nodos con coordenadas NULL o sospechosas
Ninguno. ✅

## 5. Cruce con GeoJSON de OSM
| nombre | coord API (lat, lon) | coord OSM (lat, lon) | distancia (m) | alerta |
|---|---|---|---|---|
| Adventure Isle | (48.872736, 2.773160) | (48.872594, 2.773317) | 19.5 | ✅ |
| Alice's Curious Labyrinth | (48.874461, 2.774518) | (48.874490, 2.774487) | 4.0 | ✅ |
| Autopia, presented by Avis | (48.873417, 2.778797) | (48.873234, 2.778926) | 22.5 | ✅ |
| Big Thunder Mountain | (48.871528, 2.774787) | (48.871274, 2.774517) | 34.5 | ✅ |
| Blanche-Neige et les Sept Nains® | (48.873445, 2.775298) | (48.873285, 2.775308) | 17.8 | ✅ |
| Buzz Lightyear Laser Blast | (48.873430, 2.777947) | (48.873610, 2.777467) | 40.4 | ⚠️ > 40 m |
| Casey Jr. – le Petit Train du Cirque | (48.875176, 2.774151) | (48.875386, 2.774176) | 23.5 | ✅ |
| Disneyland Railroad Discoveryland Station | (48.874733, 2.778446) | (48.874721, 2.779414) | 70.8 | ⚠️ > 40 m |
| Disneyland Railroad Fantasyland Station | (48.874647, 2.773755) | (48.874623, 2.773573) | 13.6 | ✅ |
| Disneyland Railroad Frontierland Depot | (48.870246, 2.772255) | (48.870194, 2.772139) | 10.3 | ✅ |
| Disneyland Railroad Main Street Station | (48.870814, 2.779090) | (48.870795, 2.779123) | 3.2 | ✅ |
| Disneyland Railroad Main Street Station | (48.870821, 2.779071) | (48.870795, 2.779123) | 4.8 | ✅ |
| Dumbo the Flying Elephant | (48.874152, 2.774606) | (48.873993, 2.774585) | 17.7 | ✅ |
| Frontierland Playground | (48.870336, 2.774223) | — | — | ⚠️ sin match |
| Horse-Drawn Streetcars | (48.871058, 2.778806) | (48.871039, 2.778876) | 5.6 | ✅ |
| Indiana Jones™ and the Temple of Peril | (48.872429, 2.772029) | (48.872080, 2.771849) | 41.0 | ⚠️ > 40 m |
| "it's a small world" | (48.874690, 2.776084) | (48.874853, 2.776071) | 18.2 | ✅ |
| La Cabane des Robinson | (48.872336, 2.773744) | (48.872333, 2.773720) | 1.8 | ✅ |
| La Galerie de la Belle au Bois Dormant | (48.873101, 2.776212) | (48.873248, 2.775937) | 25.9 | ✅ |
| La Tanière du Dragon | (48.873080, 2.775918) | (48.873053, 2.775773) | 11.0 | ✅ |
| Le Carrousel de Lancelot | (48.873908, 2.775168) | (48.873739, 2.775372) | 24.0 | ✅ |
| Le Passage Enchanté d'Aladdin | (48.872441, 2.775416) | (48.872448, 2.775496) | 5.9 | ✅ |
| Le Pays des Contes de Fées, presented by Vittel | (48.875190, 2.774483) | (48.875343, 2.774695) | 23.0 | ✅ |
| Les Mystères du Nautilus | (48.873432, 2.779553) | (48.873461, 2.779596) | 4.5 | ✅ |
| Les Voyages de Pinocchio | (48.873545, 2.775157) | (48.873372, 2.775017) | 21.8 | ✅ |
| Mad Hatter's Tea Cups | (48.874365, 2.775025) | (48.874404, 2.775165) | 11.1 | ✅ |
| Main Street Vehicles | (48.871327, 2.778946) | (48.870909, 2.778460) | 58.5 | ⚠️ > 40 m |
| Mickey’s PhilharMagic | (48.874460, 2.779849) | (48.874486, 2.779854) | 2.9 | ✅ |
| Orbitron® | (48.873486, 2.778457) | (48.873563, 2.778384) | 10.1 | ✅ |
| Peter Pan's Flight | (48.873838, 2.774080) | (48.873757, 2.773746) | 26.1 | ✅ |
| Phantom Manor | (48.870977, 2.776827) | (48.870337, 2.777227) | 76.9 | ⚠️ > 40 m |
| Pirate Galleon | (48.872927, 2.773621) | (48.872909, 2.773736) | 8.7 | ✅ |
| Pirates' Beach | (48.87274, 2.773771) | — | — | ⚠️ sin match |
| Pirates of the Caribbean | (48.873493, 2.773381) | (48.873837, 2.772517) | 73.9 | ⚠️ > 40 m |
| Rustler Roundup Shootin' Gallery | (48.871546, 2.775611) | (48.871497, 2.775526) | 8.3 | ✅ |
| Star Tours: The Adventures Continue* | (48.874677, 2.778782) | (48.874910, 2.779051) | 32.5 | ✅ |
| Star Wars Hyperspace Mountain | (48.873651, 2.778863) | (48.874072, 2.779286) | 56.1 | ⚠️ > 40 m |
| Thunder Mesa Riverboat Landing | (48.871173, 2.776563) | (48.871132, 2.776419) | 11.5 | ✅ |

Sin match en OSM: Frontierland Playground, Pirates' Beach.
Esperado sin match: Frontierland Playground, Pirates' Beach ✅

## 6. Fechas disponibles en `tiempos_espera`
`completa` = true si nodos con dato en esa fecha == máximo de nodos con dato entre todas las fechas (máximo observado: 33).

| fecha | nodos con dato (de 37) | nodos con espera = 0 | completa | observación |
|---|---|---|---|---|
| 2026-11-01 | 33 | 9 | true |  |
| 2026-11-02 | 33 | 9 | true |  |
| 2026-11-03 | 33 | 9 | true |  |
| 2026-11-04 | 33 | 9 | true |  |
| 2026-11-05 | 33 | 9 | true |  |
| 2026-11-06 | 21 | 12 | false | día en curso |

## 6b. Detalle de esperas

### Nodos sin dato por fecha (reconciliación con §6)
La §6 cuenta, por fecha, cuántos de los 37 nodos tienen al menos una fila en `tiempos_espera` para esa fecha. Ese conteo varía por fecha y **no** es lo mismo que "nunca tiene dato en ninguna fecha" (eso se lista en la siguiente subsección, con 3 nodos). La diferencia (p. ej. 4 nodos sin dato el 2026-11-01 vs. 3 nodos sin dato nunca) se explica porque un nodo puede tener dato en unas fechas y no en otras.

| fecha | nodos sin dato (nombre) |
|---|---|
| 2026-11-01 | Disneyland Railroad Discoveryland Station, Disneyland Railroad Frontierland Depot, Disneyland Railroad Main Street Station, Pirate Galleon |
| 2026-11-02 | Disneyland Railroad Frontierland Depot, Disneyland Railroad Main Street Station, Les Voyages de Pinocchio, Pirate Galleon |
| 2026-11-03 | Disneyland Railroad Frontierland Depot, Disneyland Railroad Main Street Station, Les Voyages de Pinocchio, Pirate Galleon |
| 2026-11-04 | Disneyland Railroad Frontierland Depot, Disneyland Railroad Main Street Station, Les Voyages de Pinocchio, Pirate Galleon |
| 2026-11-05 | Disneyland Railroad Frontierland Depot, Disneyland Railroad Main Street Station, Les Voyages de Pinocchio, Pirate Galleon |
| 2026-11-06 | Adventure Isle, Blanche-Neige et les Sept Nains®, Casey Jr. – le Petit Train du Cirque, Disneyland Railroad Discoveryland Station, Disneyland Railroad Fantasyland Station, Disneyland Railroad Frontierland Depot, Disneyland Railroad Main Street Station, Frontierland Playground, La Cabane des Robinson, Le Carrousel de Lancelot, Le Passage Enchanté d'Aladdin, Le Pays des Contes de Fées, presented by Vittel, Les Mystères du Nautilus, Les Voyages de Pinocchio, Pirate Galleon, Pirates' Beach |

### Nodos del grafo sin ninguna fila en `tiempos_espera` (ninguna fecha)
| id | nombre |
|---|---|
| 0d9296c0-a76c-4578-b0f9-2ff4b4e385b5 | Disneyland Railroad Main Street Station |
| 53895b6d-d25d-4e08-a489-0c3d47dd183f | Disneyland Railroad Frontierland Depot |
| 76e9e917-fe07-49d5-b604-f65d831210fa | Pirate Galleon |

### Nodos con `tiempo_espera_minutos = 0` en 2026-11-01
| id | nombre | alguna_vez_>0 |
|---|---|---|
| 03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79 | Frontierland Playground | false |
| 07782089-5e83-4bee-8a39-735818551844 | Le Passage Enchanté d'Aladdin | false |
| 2aa73e46-8dcf-4201-b334-db31e6e6ca06 | Pirates' Beach | false |
| 38bafc85-cb48-488e-aa68-3e2d01ae6a10 | La Galerie de la Belle au Bois Dormant | false |
| 63dfcdab-86c2-4185-99b1-5a353d81bb52 | Adventure Isle | false |
| 6bb88973-80d0-45cf-bffe-433f1c551362 | Horse-Drawn Streetcars | false |
| 83fa9e7f-4a25-4bee-8e61-4fb8c59cd350 | La Tanière du Dragon | false |
| a970c245-4924-48bd-bced-efc14850b116 | Mickey’s PhilharMagic | false |
| bcbd2214-0f75-4cae-8cff-087adf621330 | Rustler Roundup Shootin' Gallery | false |

## 7. Estructura del grafo
- Componentes conexos: **1** (esperado 1).
- Aristas no dirigidas únicas: **39** (esperado 39).
- Todas las aristas tienen el número de filas esperado (4 para las originales, 2 para las agregadas por `db/03`) con el mismo `tiempo_recorrer` en ambos sentidos. ✅

### Aristas con `tiempo_recorrer` >= 5 min (esperado: ninguna)
Ninguna. ✅

## 8. Correcciones de datos (`db/03-correccion-conexiones.sql`)
`scrapper.cpp` **conserva la versión original** de `conexiones_manuales` sin modificar (invariante del proyecto). La corrección se aplica como una migración posterior e idempotente sobre `conexiones_parques`, ejecutada por `db/03-correccion-conexiones.sql` tras `01-init.sql` y `02-seed.sql`.

**Problema detectado:** en `conexiones_manuales`, Mickey’s PhilharMagic está conectado con Dumbo the Flying Elephant y Peter Pan's Flight (Fantasyland), pero su ubicación real (API y OSM) está en Discoveryland. Esto generaba dos aristas (~385 m y ~428 m, 5 min) que cruzaban el parque y sobreestimaban `d_walk` hacia Discoveryland.

### Aristas eliminadas
| nodo A | nodo B |
|---|---|
| Dumbo the Flying Elephant | Mickey’s PhilharMagic |
| Peter Pan's Flight | Mickey’s PhilharMagic |

### Aristas agregadas (distancia Haversine recalculada y `tiempo_recorrer` vigente en la BD)
| nodo A | nodo B | distancia (m) | tiempo_recorrer (min) |
|---|---|---|---|
| Dumbo the Flying Elephant | Peter Pan's Flight | 52 | 1 |
| Mickey’s PhilharMagic | Star Tours: The Adventures Continue* | 82 | 1 |
| Mickey’s PhilharMagic | Les Mystères du Nautilus | 116 | 1 |

`tiempo_recorrer` se calcula con la misma regla que `scrapper.cpp`: `max(1, round(haversine_m / 80))` (80 m/min).
