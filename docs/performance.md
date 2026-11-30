# Rendimiento

Fecha: 2026-06-13. Reproducible con `cargo bench -p downscale-core`
(microbenchmarks) y `scripts/benchmark_vs_python.py` (cross-language).
Toolchain rustc 1.94.1, perfil release (`lto = true`, `codegen-units = 1`).

## Microbenchmarks (criterion)

Tamaño del caso Quinta Normal: 17 430 días de calibración, 7 470 de
validación, 100 cuantiles. Mediana de la estimación de criterion.

| Operación | Tiempo |
|---|---|
| EQM — calibrar (`fit`) | 434 µs |
| EQM — aplicar (`apply`) | 165 µs |
| QDM — aplicar | 264 µs |
| QM paramétrico gamma — calibrar (MLE) | 330 µs |
| QM paramétrico gamma — aplicar (inversa gamma) | 3.55 ms |
| Análogos k=10 — predecir (4 predictores) | 283 ms |
| Regresión OLS — calibrar | 875 µs |

La aplicación del QM paramétrico es ~20× más lenta que la del EQM por la
inversa de la gamma incompleta (Newton/Halley por valor). Los análogos usan
un k-d tree (búsqueda k-NN exacta, O(log n) promedio por consulta): bajaron
de 1.14 s a 283 ms (~4×) en este microbenchmark, que es el peor caso —
predictores uniformes en 4-D, donde la poda del árbol es menos efectiva.
Con predictores reales correlacionados o `k` menor el speedup es mayor. El
test `kdtree_knn_matches_bruteforce` verifica que da el mismo conjunto de
análogos que la fuerza bruta.

## Comparación cross-language

Corrección completa (calibrar + aplicar) sobre el dataset Quinta Normal,
100 cuantiles, multiplicativo, mediana de 50 repeticiones. Para xclim/xsdba
se fuerza el cómputo (`.values`) porque su evaluación es perezosa (dask).

| Método | Implementación | Tiempo | Speedup |
|---|---|---|---|
| EQM | **downscale-rs** | **1.49 ms** | 1.0× (ref) |
| EQM | cmethods | 16.8 ms | 11× |
| EQM | xsdba (xclim) | 233 ms | 156× |
| QDM | **downscale-rs** | **1.93 ms** | 1.0× (ref) |
| QDM | xsdba (xclim) | 240 ms | 125× |

### Interpretación honesta

- **11× vs cmethods** es la comparación algoritmo-a-algoritmo: cmethods es
  NumPy puro sin framework, igual que downscale-rs opera sobre arrays
  planos. Es el speedup atribuible al lenguaje y al diseño.
- **125–156× vs xsdba** incluye el costo del stack xarray/dask que xclim
  impone (construcción de `DataArray`, grupos, scheduler perezoso). Es el
  speedup real que ve un usuario que adopta el flujo xclim, pero parte de
  la diferencia es overhead de framework, no de algoritmo.

Ambos números son reales y relevantes según con qué se compare. El mensaje
del motor: una corrección que toma cientos de milisegundos en el ecosistema
Python ocurre en ~1–2 ms aquí, sin cadena de dependencias y con un binario
único. Esa ventaja de dos órdenes de magnitud vale para **una serie**; con
muchas celdas el costo fijo de xarray se amortiza y la ventaja baja a unas
3.5× (sección siguiente).

## Escalamiento con el número de celdas (2026-11-30)

`scripts/benchmark_grid.py`: campo sintético de precipitación `[time,
cell]` (gamma con masa en cero), 10.000 pasos de tiempo, EQM
multiplicativo con 100 cuantiles y nodos midpoint. Cada implementación
calibra y aplica sobre la misma serie del modelo, de modo que las tres
hacen el mismo trabajo; se verificó que entregan resultados equivalentes
(P99 de |Δ| 0.07 mm entre downscale-rs y xsdba en una grilla de prueba).
Mediana de 5 repeticiones (3 con 4096 celdas), tras una de calentamiento.

| Celdas | downscale-rs (1 hilo) | xsdba (numpy) | xsdba (dask, 4 hilos) | xsdba / downscale-rs |
|---|---|---|---|---|
| 1 | 1.0 ms | 71.7 ms | 149.0 ms | 74× |
| 16 | 21.2 ms | 114.4 ms | 367.8 ms | 5.4× |
| 256 | 0.36 s | 1.19 s | 1.18 s | 3.3× |
| 4096 | 6.07 s | 21.9 s | 20.2 s | 3.6× (3.3× con dask) |

Costo por celda: downscale-rs 1.0–1.5 ms; xsdba 4.6–5.4 ms con muchas
celdas.

### Qué dice y qué no dice

- **El 74× con una celda es costo fijo de xarray** (unos 70 ms por
  llamada), no del algoritmo. Desde unos cientos de celdas la razón se
  estabiliza en 3.3–3.6×, que es la ventaja por celda.
- **dask con 4 hilos no acelera a xsdba** en este tamaño (20.2 s contra
  21.9 s sin dask): el trabajo por bloque no escala con los hilos.
- **downscale-rs usa un solo hilo.** `correct_grid` recorre las celdas en
  serie; como las celdas son independientes, paralelizarlo es directo, pero
  no está hecho. El resultado de arriba es un hilo contra cuatro.
- **Condiciones de la medición**: portátil Intel i5-8250U (4 núcleos, 8
  hilos), trabajo limitado a 4 núcleos con `correr --cpu 4`, y con otra
  carga en el equipo (load average ~11 al iniciar). La dispersión entre
  repeticiones fue menor a 5 %, pero las cifras absolutas deben repetirse
  en una máquina dedicada antes de ir a un paper.
- Todo cabe en memoria. No se probó el caso fuera de memoria, donde dask
  tiene una ventaja que este benchmark no mide.

## Metodología

- Se mide solo el cómputo (datos ya en memoria); no incluye lectura de CSV
  ni serialización. Para xsdba los `DataArray` se construyen una vez fuera
  del lazo cronometrado.
- 3 repeticiones de calentamiento antes de medir, para excluir el costo de
  importación/JIT y el primer toque de caché.
- Mismo número de cuantiles (100), mismo tipo (multiplicativo), mismo
  dataset real en las tres implementaciones.
