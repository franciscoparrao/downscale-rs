# Rendimiento

Fecha: 2026-06-13; medido de nuevo el 2026-12-06 con el caso 1979–2018 y el
equipo sin otra carga pesada (load average 0.25 antes de empezar; los
benchmarks mismos lo llevan a ~1.5). Las tablas se generan desde
`paper/results/{microbench,benchmark_series,benchmark_grid}.csv` con
`scripts/docs_tables.py`.

Reproducir:

1. `cargo bench -p downscale-core` y luego `python scripts/collect_microbench.py`.
2. `correr --cpu 4 .venv/bin/python scripts/benchmark_vs_python.py`.
3. `correr --cpu 4 .venv/bin/python scripts/benchmark_grid.py`.

Equipo: portátil Intel Core i5-8250U (4 núcleos, 8 hilos), 30 GB de RAM,
Linux. Rust 1.100.0, perfil release con `lto = true` y `codegen-units = 1`.
Python 3.14, NumPy 2.5.5, xarray 2026.9.0, dask 2026.11.0, xsdba 0.8.0,
python-cmethods 2.3.2.

## Microbenchmarks (criterion)

Series sintéticas de precipitación con el tamaño del caso Quinta Normal
(10 019 días de calibración, 4 294 de validación), 100 cuantiles. Media de
criterion e intervalo de confianza del 95 %.

<!-- table:microbench -->
| Operación | Media | IC 95 % |
|---|---|---|
| EQM, calibrate | 405 µs | 388 µs – 421 µs |
| EQM, apply | 77 µs | 77 µs – 77 µs |
| QDM, apply | 121 µs | 121 µs – 122 µs |
| Parametric QM (mixed gamma), calibrate | 127 µs | 126 µs – 127 µs |
| Parametric QM (mixed gamma), apply | 1.43 ms | 1.42 ms – 1.43 ms |
| Analogues, k = 10, predict (4 predictors) | 24.38 ms | 24.33 ms – 24.45 ms |
| Linear regression, calibrate | 413 µs | 411 µs – 414 µs |
<!-- /table -->

Aplicar el QM paramétrico es más lento que aplicar el EQM porque invierte la
gamma incompleta valor por valor. Los análogos usan un k-d tree exacto; el
microbenchmark es el peor caso (predictores uniformes en 4 dimensiones,
donde la poda del árbol es menos eficaz). El test
`kdtree_knn_matches_bruteforce` verifica que da los mismos análogos que la
fuerza bruta.

## Una serie: corrección completa (calibrar y aplicar)

Caso real de Quinta Normal (10 019 + 4 294 días), 100 cuantiles,
multiplicativo, mediana de 50 repeticiones tras 3 de calentamiento. Para
xsdba se fuerza el cómputo (`.values`) y los `DataArray` se construyen fuera
del lazo medido.

<!-- table:benchmark_series -->
| Método | Implementación | Mediana | Razón |
|---|---|---|---|
| EQM | downscale-rs | 179 µs | 1.0× (ref.) |
| EQM | xsdba | 24.12 ms | 134.7× |
| EQM | cmethods | 1.72 ms | 9.6× |
| QDM | downscale-rs | 228 µs | 1.0× (ref.) |
| QDM | xsdba | 32.24 ms | 141.2× |
<!-- /table -->

- **cmethods** es NumPy sin framework, como downscale-rs opera sobre
  arreglos planos: es la comparación algoritmo a algoritmo.
- **xsdba** incluye el costo del stack xarray, que con una sola serie domina
  el tiempo. Es el tiempo real que ve un usuario de ese flujo, pero no mide
  el algoritmo.

## Grilla: escalamiento con el número de celdas

`scripts/benchmark_grid.py`: campo sintético `[time, cell]` de precipitación
(gamma con masa en cero), 10 000 pasos de tiempo, EQM multiplicativo con 100
cuantiles y nodos midpoint. Cada implementación calibra y aplica sobre la
misma serie del modelo, así que las tres hacen el mismo trabajo; en una
grilla de prueba difieren en P99 0.07 mm. Mediana de 5 repeticiones (3 con
4 096 celdas) tras una de calentamiento. El rango entre la repetición más
rápida y la más lenta es como máximo el 8 % de la mediana (6 % desde 256
celdas).

<!-- table:benchmark_grid -->
| Celdas | downscale-rs (1 hilo) | xsdba (numpy) | xsdba (dask, 4 hilos) | xsdba numpy / rust | xsdba dask / rust | rust por celda |
|---|---|---|---|---|---|---|
| 1 | 410 µs | 29.47 ms | 54.69 ms | 72.2× | 133.9× | 0.41 ms |
| 16 | 8.77 ms | 47.93 ms | 146.20 ms | 5.5× | 16.7× | 0.55 ms |
| 256 | 182.35 ms | 567.89 ms | 455.81 ms | 3.1× | 2.5× | 0.71 ms |
| 4096 | 2.95 s | 11.51 s | 9.56 s | 3.9× | 3.2× | 0.72 ms |
<!-- /table -->

## Qué dicen y qué no dicen estas cifras

- **La ventaja de dos órdenes de magnitud frente a xsdba vale para una
  serie** y es costo fijo de xarray (unos 30 ms por llamada). Desde unos
  cientos de celdas la razón se estabiliza en 3–4 veces frente a xsdba con
  NumPy y en 2.5–3 veces frente a xsdba con dask.
- **dask con 4 hilos acelera a xsdba un 17–20 %** con 256 y 4 096 celdas, y
  con 16 celdas lo hace tres veces más lento.
- **downscale-rs usa un solo hilo.** `correct_grid` recorre las celdas en
  serie; como son independientes, paralelizarlo es directo, pero no está
  hecho. La comparación es un hilo contra cuatro.
- **Todo cabe en memoria.** No se probó el caso fuera de memoria, donde dask
  tiene una ventaja que este benchmark no mide.
- **Las cifras absolutas dependen del equipo.** Una medición anterior, con el
  mismo código y otra carga en el equipo, daba tiempos cerca del doble y
  razones parecidas (3.3–3.6 veces).
