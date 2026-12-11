# Experimento: formulaciones F0–F3 con puntajes 0–10

Generado: 2026-12-11T18:06:39 · CSV: `reports/experimento_puntajes.csv` · timeout por corrida: 120 s · instancias: 8 · escenarios: U, R1, R2.

- Objetivo: min −Σ P_i·y_i + ε·Σt·x (ε = 1/(2·T_max)); las candidatas con P = 0 se excluyen antes de armar el modelo.
- Escenarios (puntajes por id de atracción, ordenados): **U** = todos 5; **R1** = enteros 0–10 (semilla 1); **R2** = 1–10 con el 30 % de los ids en 0 (semilla 2).
- **F0**: `resolver_op` con puntajes. **F1**: F0 + preprocesamiento exacto + cortes x_ij + x_ji ≤ 1. **F2**: F1 con MTZ de Desrochers–Laporte. **F3**: F1 con MTZ por tiempo.
- Segundos: `resolver_op_variante` completo (armado + `milp`) en el subproceso. ✗ = INVÁLIDA (Σ P·y o estado distinto de la referencia); ⚠ = tiempo total fuera de la tolerancia del gap de HiGHS.

## Sin límite: segundos por instancia

### Escenario U

| fecha | hora | origen | T_max | cand. (P>0) | Σ P óptimo | F0 | F1 | F2 | F3 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-11-03 | 16:30 | lenta | 270 | 31 (31) | 110 | 33.63 | 58.01 | 62.18 | 66.05 |
| 2026-11-01 | 17:30 | lenta | 270 | 32 (32) | 110 | 54.35 | 41.06 | 88.03 | 44.59 |
| 2026-11-04 | 17:30 | lenta | 210 | 31 (31) | 100 | 47.50 | 83.79 | 52.40 | 68.83 |
| 2026-11-03 | 18:30 | lenta | 150 | 31 (31) | 80 | 36.87 | 44.04 | 27.00 | 16.74 |
| 2026-11-03 | 15:30 | lenta | 330 | 31 (31) | 125 | 56.43 | 39.47 | 3.04 | 41.46 |
| 2026-11-05 | 16:30 | lenta | 270 | 31 (31) | 110 | 4.78 | 18.75 | 6.23 | 13.28 |
| 2026-11-03 | 11:30 | azar | 570 | 31 (31) | 150 | 2.10 | 3.00 | 0.80 | 1.92 |
| 2026-11-03 | 14:30 | azar | 390 | 31 (31) | 130 | 5.76 | 5.20 | 0.96 | 3.87 |

### Escenario R1

| fecha | hora | origen | T_max | cand. (P>0) | Σ P óptimo | F0 | F1 | F2 | F3 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-11-03 | 16:30 | lenta | 270 | 31 (24) | 120 | 3.01 | 3.77 | 4.02 | 4.11 |
| 2026-11-01 | 17:30 | lenta | 270 | 32 (25) | 122 | 1.45 | 1.83 | 0.79 | 3.01 |
| 2026-11-04 | 17:30 | lenta | 210 | 31 (24) | 113 | 1.68 | 4.99 | 2.53 | 4.38 |
| 2026-11-03 | 18:30 | lenta | 150 | 31 (24) | 91 | 3.30 | 4.99 | 4.17 | 4.23 |
| 2026-11-03 | 15:30 | lenta | 330 | 31 (24) | 130 | 3.74 | 2.98 | 2.43 | 4.74 |
| 2026-11-05 | 16:30 | lenta | 270 | 31 (24) | 120 | 3.70 | 5.03 | 0.81 | 1.14 |
| 2026-11-03 | 11:30 | azar | 570 | 31 (24) | 141 | 0.54 | 0.64 | 0.60 | 0.80 |
| 2026-11-03 | 14:30 | azar | 390 | 31 (24) | 139 | 1.37 | 0.71 | 0.68 | 0.96 |

### Escenario R2

| fecha | hora | origen | T_max | cand. (P>0) | Σ P óptimo | F0 | F1 | F2 | F3 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-11-03 | 16:30 | lenta | 270 | 31 (22) | 107 | 2.15 | 2.00 | 0.45 | 2.56 |
| 2026-11-01 | 17:30 | lenta | 270 | 32 (23) | 110 | 0.41 | 0.43 | 0.48 | 0.69 |
| 2026-11-04 | 17:30 | lenta | 210 | 31 (22) | 99 | 2.49 | 3.55 | 1.37 | 3.39 |
| 2026-11-03 | 18:30 | lenta | 150 | 31 (22) | 87 | 0.39 | 0.36 | 0.38 | 0.06 |
| 2026-11-03 | 15:30 | lenta | 330 | 31 (22) | 114 | 4.79 | 4.70 | 8.57 | 7.56 |
| 2026-11-05 | 16:30 | lenta | 270 | 31 (22) | 107 | 1.51 | 2.03 | 0.53 | 2.92 |
| 2026-11-03 | 11:30 | azar | 570 | 31 (22) | 127 | 0.59 | 0.58 | 0.42 | 0.38 |
| 2026-11-03 | 14:30 | azar | 390 | 31 (22) | 120 | 6.07 | 7.86 | 5.93 | 11.52 |

## Sin límite: resumen por escenario y variante

Máx, p95 y mediana sobre las corridas terminadas. Speedup = media geométrica de seg(F0)/seg(Fk) donde ambas terminaron.

| escenario | variante | terminadas | timeouts | máx s | p95 s | mediana s | speedup vs F0 | inválidas |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| U | F0 | 8/8 | 0 | 56.43 | 55.70 | 35.25 | 1.00× | 0 |
| U | F1 | 8/8 | 0 | 83.79 | 74.76 | 40.26 | 0.75× | 0 |
| U | F2 | 8/8 | 0 | 88.03 | 78.98 | 16.61 | 1.76× | 0 |
| U | F3 | 8/8 | 0 | 68.83 | 67.86 | 29.10 | 0.96× | 0 |
| R1 | F0 | 8/8 | 0 | 3.74 | 3.73 | 2.35 | 1.00× | 0 |
| R1 | F1 | 8/8 | 0 | 5.03 | 5.02 | 3.38 | 0.82× | 0 |
| R1 | F2 | 8/8 | 0 | 4.17 | 4.12 | 1.62 | 1.32× | 0 |
| R1 | F3 | 8/8 | 0 | 4.74 | 4.62 | 3.56 | 0.85× | 0 |
| R2 | F0 | 8/8 | 0 | 6.07 | 5.62 | 1.83 | 1.00× | 0 |
| R2 | F1 | 8/8 | 0 | 7.86 | 6.75 | 2.02 | 0.91× | 0 |
| R2 | F2 | 8/8 | 0 | 8.57 | 7.64 | 0.50 | 1.43× | 0 |
| R2 | F3 | 8/8 | 0 | 11.52 | 10.13 | 2.74 | 0.94× | 0 |

## Calidad bajo límite

Mismas corridas con `time_limit` de HiGHS. Equivalente Vercel = límite local × 2.25 (factor CPU medido). Diferencia = Σ P óptimo sin límite − Σ P obtenido (sin solución ⇒ se pierde todo el puntaje). «Óptimo verificado» = el solver terminó con status óptimo antes del límite.

| límite local | ≈ Vercel | variante | escenario | corridas | óptimo verificado | Σ P = óptimo | dif. máx (pts) | sin solución | mip_gap máx |
|---:|---:|---|---|---:|---:|---:|---:|---:|---:|
| 4 s | ~9 s | F0 | U | 8 | 25 % | 75 % | 10 | 0 | 0.151 |
| 4 s | ~9 s | F0 | R1 | 8 | 88 % | 100 % | 0 | 0 | 0.013 |
| 4 s | ~9 s | F0 | R2 | 8 | 75 % | 100 % | 0 | 0 | 0.0087 |
| 4 s | ~9 s | F0 | **todos** | 24 | 62 % | 92 % | 10 | 0 | 0.151 |
| 4 s | ~9 s | F1 | U | 8 | 12 % | 75 % | 110 | 1 | 0.0626 |
| 4 s | ~9 s | F1 | R1 | 8 | 62 % | 88 % | 1 | 0 | 0.0444 |
| 4 s | ~9 s | F1 | R2 | 8 | 75 % | 100 % | 0 | 0 | 0.00834 |
| 4 s | ~9 s | F1 | **todos** | 24 | 50 % | 88 % | 110 | 1 | 0.0626 |
| 9 s | ~20 s | F0 | U | 8 | 38 % | 88 % | 5 | 0 | 0.078 |
| 9 s | ~20 s | F0 | R1 | 8 | 100 % | 100 % | 0 | 0 | 9.36e-05 |
| 9 s | ~20 s | F0 | R2 | 8 | 100 % | 100 % | 0 | 0 | 8.69e-05 |
| 9 s | ~20 s | F0 | **todos** | 24 | 79 % | 96 % | 5 | 0 | 0.078 |
| 9 s | ~20 s | F1 | U | 8 | 25 % | 88 % | 5 | 0 | 0.0625 |
| 9 s | ~20 s | F1 | R1 | 8 | 100 % | 100 % | 0 | 0 | 9.36e-05 |
| 9 s | ~20 s | F1 | R2 | 8 | 100 % | 100 % | 0 | 0 | 8.69e-05 |
| 9 s | ~20 s | F1 | **todos** | 24 | 75 % | 96 % | 5 | 0 | 0.0625 |
| 13 s | ~29 s | F0 | U | 8 | 38 % | 88 % | 5 | 0 | 0.0734 |
| 13 s | ~29 s | F0 | R1 | 8 | 100 % | 100 % | 0 | 0 | 9.36e-05 |
| 13 s | ~29 s | F0 | R2 | 8 | 100 % | 100 % | 0 | 0 | 8.69e-05 |
| 13 s | ~29 s | F0 | **todos** | 24 | 79 % | 96 % | 5 | 0 | 0.0734 |
| 13 s | ~29 s | F1 | U | 8 | 25 % | 88 % | 5 | 0 | 0.0625 |
| 13 s | ~29 s | F1 | R1 | 8 | 100 % | 100 % | 0 | 0 | 9.36e-05 |
| 13 s | ~29 s | F1 | R2 | 8 | 100 % | 100 % | 0 | 0 | 8.69e-05 |
| 13 s | ~29 s | F1 | **todos** | 24 | 75 % | 96 % | 5 | 0 | 0.0625 |
