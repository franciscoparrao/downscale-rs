# downscale-rs — Downscaling estadístico y bias correction de clima en Rust

> **Estado:** MVP en desarrollo. Creado 2026-06-10; primer código 2026-06-10.
> Familia de motores Rust del autor: SurtGIS, Hydroflux, Smelt, Anvil, Cantus, Criterium.
> Doc madre: `~/proyectos/ideas-motores-rust.md` (idea C2).

## ESTADO VIGENTE DE DATOS Y RESULTADOS (2026-12-04) — manda sobre el resto
Las secciones fechadas en junio de 2026 más abajo conservan cifras
históricas (ERA5 1950–2018, día mal alineado, API sin modelo fijo). **Las
cifras vigentes están en `docs/` y en `paper/results/`**; este bloque resume
las decisiones y los resultados actuales.

**Flujo de cifras.** Cada experimento escribe su CSV en `paper/results/`;
`python scripts/docs_tables.py` rellena las tablas de `docs/` (entre
marcadores `<!-- table:NOMBRE -->`) y `--check` falla si alguna quedó
desactualizada. No editar esas tablas a mano. Las cifras de la PROSA de los
docs sí son manuales: revisarlas contra las tablas tras regenerar.

**Tres reglas de datos (gotchas críticos).** Todo ERA5 que se paree con
estaciones o CR2MET se obtiene con `scripts/era5_window.py`:
1. **Ventana 12–12 UTC** desde ERA5 horario, etiquetada con el día de inicio
   (día pluviométrico de CR2 y de CR2MET). Nunca `daily=` de Open-Meteo
   (corta a 0 h UTC). La API etiqueta la precipitación horaria con el FIN de
   la hora ("preceding hour sum"): `daily_window(how="sum")` usa las
   etiquetas 13..12; las variables instantáneas (`how="mean"`), 12..11.
   Corregido el 2026-12-04 (antes las sumas acumulaban 11–11 UTC). Máximo
   de la correlación diaria obs–ERA5 a las 12 UTC en 6 de 9 estaciones (13
   y 11 en otras dos); Quinta Normal 1979–2018: 0.845 con el día de
   observación vs 0.617 con el agregado diario de la API. Con todo lo demás
   fijo, la ventana invierte la comparación de métodos: con el agregado de
   la API la regresión le gana al EQM en RMSE (3.07 vs 3.66); con el día de
   observación empatan (1.96 vs 1.96) (`scripts/data_choices.py`).
2. **`models=era5` explícito.** Sin él la API mezcla modelos: IFS desde 2017
   en precipitación (2017 en Quinta Normal: 438 vs 558 mm) y otro modelo
   para temperatura y variables sinópticas en todo el período.
3. **Período 1979–2018** (`PERIOD_START`). ERA5 tiene un quiebre en 1979:
   la razón obs/ERA5 cambia de nivel en Santiago, Concepción, Valdivia y
   Puerto Montt. Decisión del usuario 2026-11-30. El registro 1950–2018
   queda solo como diagnóstico. Coyhaique tiene además un salto propio
   ~1970 (1616 → ~1000 mm/año), fuera del período.
Cachés: `data/stations/hourly/` (vigentes); `data/stations/gmt/`,
`data/stations/hourly/mixed_ifs/` y `data/era5_quinta_normal_*.csv`
(obsoletos).

**Resultados vigentes (Quinta Normal salvo indicación, split 70/30).**
- Caso base EQM: KS 0.148 → 0.011 (endpoints) / 0.008 (midpoint); sesgo
  +0.592 → +0.035 mm/d; RMSE 2.694 → 1.957 (−27 %). Bootstrap: KS corregido
  0.008 [0.006, 0.022]; sesgo corregido no distinguible de cero.
- Paridad (`docs/parity.md`): rust ≡ réplica NumPy (5e-4); rust vs xsdba con
  nodos midpoint P99 0.073 mm, máx 0.43; cmethods no corrige días húmedos
  (KS 0.148 = crudo); QDM rust vs xsdba máx 0.17 mm (KS 0.018 vs 0.021);
  MBCn vs xsdba.MBCn estadísticamente equivalentes. **Retirado**: "QDM
  propio mejor que xsdba (0.0147 vs 0.0301)", no se reproduce.
- **MBCn tiene dos formas** (2026-12-02): `mbcn_projection(obs, hist, proj,
  kinds)` es la de tres muestras de Cannon 2018 con QDM (conserva la señal
  de cambio; contrastada paso a paso con la función `MBCn` del paquete R
  `MBC`; binding Python devuelve `(hist, proj)`); `mbcn(obs, model)` es la de
  dos muestras. Datos reales, validación: corr pr–temp obs −0.157, MBCn-3
  −0.174, QM −0.181, crudo −0.231; media pr obs 0.655, MBCn-3 0.752, MBCn-2
  1.043 (la de dos muestras impone el clima de calibración). Paridad vs
  xsdba.MBCn: medias pr 0.795 vs 0.791, temp 14.53 vs 14.54. Correr el
  paquete R `MBC` sigue pendiente (R no instalado).
- Predictores (`docs/predictors.md`): análogos k=10-all (1.931), regresión
  (1.937–1.965) y EQM (1.957) EMPATAN en RMSE; solo el EQM mantiene además
  la distribución (KS 0.011 vs 0.20 y 0.12–0.36); análogos k=1-all mejor KS
  (0.0056).
- 9 estaciones (`docs/multistation.md`): el EQM mejora el KS en las 9;
  reducción media 91 % donde KS crudo > 0.1. Arica: con 100 cuantiles el
  total corregido es −100 % con KS 0.003 (el KS no valida en hiperárido).
- **Split inverso**: con 1950–2018 el residuo del EQM es antisimétrico
  (±11–36 %) y QDM no lo arregla; con 1979–2018 cae a ±6 % en 6 de 7 (queda
  Punta Arenas ±13–14 %) y ERA5 sí reproduce la megasequía (Santiago: obs
  −14.9 %, ERA5 −13.9 %). El residuo era el quiebre de ERA5 y el salto de
  Coyhaique: el split inverso sirve como control de calidad de datos.
- GCM (`docs/gcm-validation.md`, cal 1979–1999): **la Climate API de
  Open-Meteo corrige por defecto los HighResMIP hacia ERA5-Land** (reescala a
  10 km + corrección lineal mensual); `fetch_gcm.py` ahora pide
  `disable_bias_correction=true` (2026-12-05). Crudos: MPI-XR 3.7× el monto
  observado, IPSL 3.6×, MRI 3.2×; todos con exceso de días húmedos. El KS no
  ve el sesgo de monto (MPI-XR tiene el KS crudo más bajo, 0.058). Corregidos:
  KS 0.009–0.028. **Retirado: "el sesgo baja con la resolución".**
  Resoluciones: HighResMIP 20–51 km (tabla del servicio); CMIP6 histórico
  250/250/500 km (`nominal_resolution` de los zarr; antes decíamos
  209/208/311).
- Cuencas (`docs/basins.md`): la corrección ayuda en Perquilauquén
  (0.805 → 0.848) y Las Ramadas (0.336 → 0.395), neutra en Itata, empeora
  en Choapa (0.684 → 0.573). Pluviales robustas (<0.01 ante cambios de
  datos); nivales frágiles (hasta 0.09 y cambio de signo según la fuente de
  temperatura). rainflow: respaldo en
  `~/copias/proyectos/rainflow-2026-11-26.tar.zst` (incluye CAMELS-CL);
  extraer, compilar y pasar la ruta con `RAINFLOW_HOME`.
- Rendimiento (`docs/performance.md`, medido 2026-12-06 con el equipo en
  reposo; tablas generadas desde CSV): una serie, EQM 0.18 ms vs cmethods
  1.72 ms (9.6×) vs xsdba 24.1 ms (135×, costo fijo de xarray ~30 ms); grilla
  desde 256 celdas: 3.1–3.9× vs xsdba NumPy y 2.5–3.2× vs xsdba con dask de 4
  hilos (dask le gana 17–20 % a NumPy ahí). `correct_grid` usa 1 hilo.
  `scripts/collect_microbench.py` pasa criterion a CSV.

**Figuras del paper** (2026-12-03): `paper/figures/` con `style.py`
(Elsevier, paleta Wong, Liberation Sans descargada a `fonts/`, no
versionada), `fig02`–`fig07` y `Makefile`; salen a `paper/figures/out/` como
PDF vectorial + PNG de vista previa. Cada figura lee CSV de `paper/results/`
(los experimentos ahora los escriben). Fig. 1 es un diagrama en SVG
(`fig01_architecture.py`, convertido a PDF con PyMuPDF; no hay Inkscape ni
LaTeX en el equipo). Tabla 1 (comparación con xsdba, cmethods, ibicus, SBCK,
qmap, MBC; cada dato con su fuente) en `paper/tables/table1_software.md`.
R no está instalado: figuras en matplotlib.

**Scripts nuevos**: `docs_tables.py`, `era5_window.py`, `diagnose_era5_break.py`,
`benchmark_grid.py`, `parity_mbcn.py`; `parity_quinta_normal.py` imprime
todas las cifras de parity.md; `examples/paper_sensitivity.rs` (sensibilidad,
bootstrap, split inverso). Entorno: `.venv` (Python 3.14) con
`../../.venv/bin/maturin develop --release` desde `crates/downscale-python`
(PyO3/numpy 0.30), xsdba 0.8.0, python-cmethods; `cargo` en `~/.cargo/bin`
(fuera del PATH). Outline del paper: `paper/outline.workbook.md`.

## Qué es
Motor para corrección de sesgo y downscaling estadístico de variables
climáticas (GCM/RCM → escala local), reproducible y rápido.

## El gap que llena
Tienes carpetas `downscaling` y `super-resolution-dem` pero no un motor
operacional. El campo es scripts Python dispersos (xclim, cmethods). Rust lo
hace determinista y batch-friendly para muchos puntos/grillas.

## Forzantes multi-sitio para rainflow (2026-06-15)
`forcing.rs` gana `areal_average(sets, weights)`: promedio areal ponderado
(Thiessen/área/uniforme) de N forzantes → forzante de cuenca, recortado al
período común, mismas variables. CLI `downscale areal --forcing a.csv
--forcing b.csv --weight 0.6 --weight 0.4 -o cuenca.csv`. Verificado e2e:
2 sitios → areal → `rainflow run` GR4J 24.905 pasos. Dos caminos multi-sitio
documentados en forcing-interface.md: (1) cuencas independientes →
`rainflow batch`; (2) areal cuando una cuenca tiene varias estaciones. La
banda de elevación NO usa esto (rainflow hbv-bands deriva bandas con
gradientes TCALT/PCALT desde una forzante). 74 tests lib.

## k-d tree para análogos (2026-06-15)
`analog.rs` ahora usa un k-d tree (búsqueda k-NN exacta, sin deps) en vez de
fuerza bruta. Microbenchmark análogos k=10 predict: 1.14 s → 283 ms (~4× en
el peor caso: predictores uniformes 4-D; mayor con datos reales correlacionados
o k menor). Test `kdtree_knn_matches_bruteforce` + `predict_matches_bruteforce_idw`
garantizan resultados idénticos a la fuerza bruta. API pública sin cambios.
95 tests Rust. docs/performance.md actualizado.

## Rendimiento (2026-06-13) — `docs/performance.md`
Microbenchmarks criterion (`cargo bench`) + comparación cross-language
(`scripts/benchmark_vs_python.py`). Corrección EQM completa del caso Quinta
Normal: **1.5 ms** en downscale-rs vs **16.8 ms cmethods (11×)** y
**233 ms xsdba/xclim (156×)**. QDM 1.9 ms vs 240 ms xsdba (125×). El 11× vs
cmethods es algoritmo-a-algoritmo (NumPy puro); el 125–156× vs xsdba incluye
el overhead real del stack xarray/dask. Demuestra el sello del portafolio
("determinista y rápido") — argumento directo para el paper EMS.

## Métodos v0.2 (2026-06-11)
- [x] **QDM** (`qdm.rs`, Cannon et al. 2015): preserva la señal de cambio
  cuantil a cuantil; CLI `correct --method qdm`. Paridad vs
  xsdba.QuantileDeltaMapping en Quinta Normal: coinciden dentro de 0.10 mm
  y con el mismo KS (0.0139). La cifra antigua "rust 0.0147 vs xsdba
  0.0301" no se reproduce con xsdba 0.8.0 y quedó retirada (docs/parity.md).
- [x] **Schaake shuffle** (`multivariate.rs`, Clark et al. 2004):
  restaura dependencia entre variables tras corrección univariada;
  marginales exactas + rangos de la plantilla.
- [x] **PET Hargreaves** (`pet.rs`, FAO-56): Ra de latitud+doy (test vs
  ejemplo 8 FAO), `hargreaves_from_epoch_days` para el eje de forcing.
- [x] **Predictores ricos para análogos** (`docs/predictors.md`,
  2026-06-13): 8 predictores sinópticos de superficie ERA5 (pmsl, rh,
  dewpoint, cloud, vpd, u, v, t2m) + armónicos, experimento vía bindings
  Python. Hallazgos (regenerados 2026-11-27, ventana 12–12 UTC): enriquecer
  baja RMSE de análogos k=10 de 3.17 a 2.67 (−16%); análogos k=1 + synoptic
  da el MEJOR KS de la tabla (0.0039 < EQM 0.0186); **el EQM tiene el mejor
  RMSE (2.10)**, la regresión queda en 2.39–2.44 y colapsa varianza
  (KS 0.53). El "regresión gana RMSE" anterior era efecto del día mal
  alineado.
- [x] **QDM por ventanas** (`qdm.rs::apply_windowed`): CDF de proyección por
  bloque no solapado, para escenarios largos no estacionarios. Test verifica
  que captura regímenes de cambio distintos por ventana.
- [x] **MBCn** (`mbcn.rs`, Cannon 2018): corrección multivariada iterativa
  (marginales QM + dependencia completa vía rotaciones ortogonales aleatorias
  + Schaake final). PRNG PCG y álgebra propios (sin deps). Determinista por
  seed. Test: recupera correlación de obs (Δ<0.1) y marginales (KS<0.06).
  Bindings Python (`mbcn`, `apply_windowed`). 80 tests lib + 14 Python.
- [x] **Experimento MBCn datos reales** (`docs/multivariate.md`, 2026-06-16):
  pr+temp Quinta Normal (CR2) vs ERA5, 17.793 días 1969-2018. MBCn recupera
  la correlación pr–temp observada (−0.158): MBCn −0.135 vs QM univariado
  −0.220 vs ERA5 crudo −0.277 (12–12 UTC). Ambos corrigen marginales
  (KS pr 0.152→0.01-0.02).
  Demuestra que el univariado NO corrige la dependencia y MBCn sí.

## Alcance MVP (v0.1) — COMPLETO
- [x] Bias correction: quantile mapping empírico (aditivo/multiplicativo, nodos endpoints/midpoint), paramétrico (normal y gamma mixta con masa en cero), delta change, adaptación de umbral seco/húmedo.
- [x] Downscaling por análogos (k-NN estandarizado, media ponderada por distancia inversa) y regresión lineal múltiple (OLS).
- [x] Validación: split temporal, métricas (RMSE, KS, sesgo de cuantiles) con líneas base raw vs corregido.
- [ ] (v0.2) QDM (quantile delta mapping), multivariado.

## Arquitectura tentativa
- `downscale-core`: mapeos de cuantiles, interpolación, validación.
- Targets: native (Rayon) + Python (PyO3) + CLI.
- I/O: series CSV / NetCDF mínimo / GeoTIFF (vía SurtGIS).

## Validación / paridad numérica
Cross-check contra **cmethods**/xclim sobre estaciones DGA/CR2 (Chile).

## Venue objetivo
**Environmental Modelling & Software** o revista de clima aplicado.

## Conexiones con tu ecosistema
- **rainflow / Hydroflux**: provee forzantes corregidas a los modelos hidro.
- **Smelt**: downscaling vía ML como variante.

## Estado del código (2026-06-10)
Workspace Cargo (edition 2024, resolver 3) con `crates/downscale-core` (sin I/O,
solo `thiserror`):
- `qm.rs` — `QuantileMapping::fit/fit_with_nodes/apply` (EQM, cuantiles tipo 7,
  `NodePlacement::{Endpoints,Midpoint}`, extrapolación aditiva/multiplicativa).
- `parametric.rs` — `ParametricQuantileMapping` normal y gamma mixta con masa
  en cero (MLE gamma vía Thom+Newton; corrige frecuencia de días húmedos).
- `special.rs` — ln-gamma (Lanczos), digamma/trigamma, gamma incompleta P y
  P⁻¹ (NR), normal CDF/PPF (Acklam). Verificadas contra SciPy en tests.
- `delta.rs` — `DeltaChange` aditivo/multiplicativo (perturbación de obs).
- `wetday.rs` — `WetDayCorrection` (adaptación de umbral, Themeßl 2012).
- `analog.rs` — `AnalogDownscaling` (k-NN z-score, euclidiana, media
  ponderada 1/d; matriz aplanada fila-por-día).
- `regression.rs` — `LinearDownscaling` (OLS, ecuaciones normales con
  pivoteo parcial, R² de calibración).
- `metrics.rs` — `rmse`, `mean_bias`, `ks_statistic` (2 muestras),
  `quantile_bias` (deciles + P5/P95/P99).
- `validation.rs` — `split_temporal`, `validate_split[_with]` + `QmOptions`
  → `ValidationReport` con métricas corregido vs raw.
- `forcing.rs` — interfaz de forzantes hacia rainflow: `Variable`
  (pr/pet/tmean canónicos), `ForcingSeries` (eje diario contiguo validado,
  fechas civiles Hinnant sin chrono), `ForcingSet` (alineación a período
  común + CSV canónico). Contrato: `docs/forcing-interface.md`.
- 63 tests (unitarios + integración + doctests), clippy default limpio.
- Ejemplo `quinta_normal_downscaling` (cargo example): compara raw/EQM/
  análogos/regresión en el holdout real. Resultado (12–12 UTC): EQM domina
  con un solo predictor en KS (0.019) y en RMSE (2.10); regresión RMSE 2.40
  con varianza colapsada (KS 0.62); análogos k=1 preserva distribución
  (KS 0.017) con RMSE 3.84. Análogos/
  regresión rinden con predictores ricos (campos de presión/humedad), v0.2.

`crates/downscale-cli` (binario `downscale`; deps clap + anyhow):
- `validate`: parea dos CSV `fecha,valor` por fecha y reporta
  corregido-vs-raw (RMSE, sesgo medio, KS, sesgo por cuantil).
- `correct`: calibra obs+model y escribe CSV corregido (`--target` opcional).
- `forcing`: ensambla pr+pet[+tmean] corregidos en el CSV ancho que
  consume rainflow, validando contigüidad y alineando al período común.
- Flags `--nodes endpoints|midpoint` y `--wet-day-threshold <mm>`.
- Lector CSV tolerante (headers, NA, centinela -9999 de DGA/CR2).

Integración verificada (2026-06-11): ERA5 corregido (Quinta Normal) →
`downscale forcing` → `rainflow run` GR4J, 24.905 pasos sin errores.

`crates/downscale-python` (módulo `downscale_rs`, PyO3 0.30 + numpy 0.30,
maturin; convención SurtGIS): clases espejo de la API Rust con
numpy-in/numpy-out (QuantileMapping, ParametricQuantileMapping,
DeltaChange, WetDayCorrection, AnalogDownscaling con predictores 2D,
LinearDownscaling) + funciones (rmse, mean_bias, ks_statistic,
quantile_bias, validate_split → dict). `[lib] test = false` (los tests
viven en Python: `tests/test_downscale.py`, 9 tests incl. paridad
bindings ≡ CLI en Quinta Normal). Build: `maturin build --release` +
pip install del wheel.

Hallazgo en Quinta Normal: el sesgo residual P95 (+2.0 mm) NO es llovizna
(la adaptación de umbral no lo cambia) sino **no-estacionariedad del sesgo**:
entre calibración y validación la observación cae 11 % y ERA5 no cambia
(precisado 2026-11-27, ver "Robustez para el paper").

## Prueba sobre datos reales (2026-06-10)
Quinta Normal 330020 (CR2 prDaily) vs ERA5 puntual (Open-Meteo), 24.900 días
pareados 1950–2018, QM multiplicativo, split 70/30. Resultado (12–12 UTC):
KS 0.156 → 0.019, sesgo medio 0.572 → 0.065 mm/día, RMSE −22.3%. ERA5 muestra el sesgo húmedo
clásico (llovizna excesiva); QM lo remueve. Sesgo residual en P95 (+2.0 mm)
→ motiva corrección de frecuencia de días húmedos en v0.2.
Datos y procedencia: `data/README.md` (no versionados).

## Paridad numérica (2026-06-10) — ver `docs/parity.md`
Cross-check EQM multiplicativo (100 cuantiles, split 70/30) sobre Quinta
Normal vs ERA5, reproducible con `scripts/parity_quinta_normal.py`:
- **Rust ≡ réplica NumPy del algoritmo** (Δmax 5e-4 = redondeo CSV).
- **Rust ≈ xsdba** (KS 0.0186 vs 0.0183; P99 |Δ| ≤ 0.31 mm; diferencia de
  cola por nodos `i/(n-1)` vs `(i+0.5)/n` — candidato `NodePlacement` v0.2).
- **cmethods diverge**: su CDF binned por histograma no corrige frecuencia
  de días húmedos (KS queda en 0.1561 = raw). Argumento para el paper.

## Repo (2026-06-11)
Git local con commit raíz c825282 (29 archivos, 4.402 líneas). CI GitHub
Actions (`.github/workflows/ci.yml`): fmt --check, clippy -D warnings,
test, build release — secuencia verificada localmente. LICENSE-MIT +
LICENSE-APACHE, README.md en inglés (cara pública / paper EMS).
**Sin remote aún** — crear con `gh repo create franciscoparrao/downscale-rs`.

## Pulido técnico (2026-06-14)
- [x] CLI `analog`/`regress`: downscaling por análogos/regresión sobre
  matriz de predictores (`date,col1,...`); lector `Matrix` + `pair_matrix_series`
  en series.rs; flag `--non-negative` para regresión de precipitación.
- [x] Property tests (`tests/properties.rs`, proptest): QM monótono, KS en
  [0,1] y auto-cero, sesgo medio antisimétrico, Schaake preserva marginales,
  parse/format de fecha roundtrip. 93 tests Rust en total.
- [x] Job `python` en CI: maturin build + pip install wheel + pytest
  (12 tests Python ahora en CI; el de datos reales hace pytest.skip).

## Generalización multi-estación (2026-06-19) — `docs/multistation.md`
9 estaciones del gradiente climático de Chile (Arica desierto → Punta Arenas
subpolar, lat −18 a −53, 2 a 1743 mm/año). EQM mult, split 70/30. Hallazgos:
(1) el motor generaliza operacionalmente (corre sin cambios en 9 climas);
(2) sesgo de ERA5 con gradiente latitudinal claro — catastrófico en desierto
(Arica KS crudo 0.622, "moja" Atacama) → bueno en sur lluvioso (KS ~0.02);
(3) en las 5 con sesgo sustancial (KS>0.1), reducción media 83%; (4) clave:
en el sur lluvioso el EQM empeora levemente; el residuo es sesgo NO
estacionario de ERA5 (obs cae 9–17 %, ERA5 <±5 %) y QDM no lo corrige
(corregido 2026-11-27; antes se atribuía a megasequía → QDM).
scripts/experiment_multistation.py.

## Validación con GCMs reales CMIP6 (2026-06-15) — `docs/gcm-validation.md`
4 GCMs CMIP6 (MRI-AGCM3-2-S, EC-Earth3P-HR, MPI-ESM1-2-XR, CMCC-CM2-VHR4)
vía Open-Meteo Climate API. Cierra la brecha: el motor probado con su caso
de uso declarado (GCM→local, no solo reanálisis). **Metodología
distribucional** (un GCM no asimila datos → no se parea día a día → solo
KS/sesgo/frecuencia, no RMSE; split por período 1950-99/2000-18). Hallazgos:
(1) drizzle bias universal — todos sobreestiman días húmedos (14-25% vs 10%
obs), el QM corrige a ~10%; (2) el motor corrige los 4 GCMs tan bien como
ERA5 (KS val 0.008-0.019); (3) el signo del sesgo corregido sigue la
diferencia entre el cambio del GCM y el observado entre períodos (obs −7.9 %;
MRI −2.3 % → residuo +; EC/MPI/CMCC −10 a −13 % → residuo −). Limitación cerrada con GCMs crudos
(abajo). scripts/fetch_gcm.py + experiment_gcm.py.

## Release v0.1.0 (2026-11-27)
Firma en todos los manifiestos: "Francisco Parra" (ficha
`~/vault/personas/francisco-parra.json`). **Financiamiento: FIU Frontera
137139** (string literal `MINCIENCIA + ANID + FIUF + 137139`), no el postdoc
DICYT; usarlo en README, Zenodo y el paper. DOI Zenodo pospuesto por decisión
del usuario; PyPI pendiente (falta workflow de Trusted Publishing). PyO3/numpy
0.30. `CHANGELOG.md` (Keep a Changelog) y `CITATION.cff` en la raíz.

## Corrección de grillas raster (2026-06-20) — `docs/grid.md`
`grid.rs::correct_grid` (core): corrige campo grillado aplanado [n_time×n_cells]
celda por celda (QM), máscara de mar (celda con NaN → NaN), reusa QM, sin I/O.
Binding Python `correct_grid` acepta/devuelve arrays 3D [time,lat,lon] (xarray
hace el NetCDF). Demo real (scripts/experiment_grid.py): GCM crudo MPI ~200km
sobre Chile (7×2 celdas) → corregido celda-a-celda hacia ERA5 (bulk en
centroides); sesgo areal +115 → −2 mm/año; mapa site/grid_correction.png (3
paneles GCM/ERA5/corregido, el corregido adopta estructura espacial de ERA5).
84 tests lib + 16 Python. Cierra el caso de uso raster del propósito declarado.
Arquitectura: core hace cómputo (paralelizable, celdas independientes), xarray I/O.

## Cadena multi-cuenca downscale-rs → rainflow (2026-06-19) — `docs/basins.md`
Impacto del bias correction en hidrología, 4 cuencas CAMELS-CL: 2 pluviales
(8123001 Itata, 7330001 Perquilauquén, GR4J) + 2 nivales Norte Chico (4511002
Las Ramadas, 4703002 Choapa, HBV+nieve+temperatura). ERA5 puntual → corregida
a CR2MET (QM mult para pr, add para tmean en nivales) → 3 forzantes → rainflow
split-sample. Hallazgos: (1) cadena e2e funciona en GR4J y HBV; (2) corrección
mejora forzante a KS ~0.008 en todas; sesgo crudo MAYOR en nivales semiáridas
(0.14/0.27) que pluviales sur (0.06/0.07) = mismo gradiente árido de multistation;
(3) impacto KGE (regenerado 2026-11-28, ERA5 12–12 UTC): la corrección ayuda
solo en Perquilauquén (0.804→0.848), neutra en Itata, EMPEORA en las dos
nivales (Las Ramadas 0.344→0.302, Choapa 0.758→0.645); ERA5 cruda supera a
CR2MET en Itata y Choapa = compensación de parámetros (modelo calibrado
absorbe sesgo forzante vía x1/los 12 de HBV). KGE nival inestable (cambia
con la ventana y con la versión de rainflow). Mensaje EMS: bias
correction importa donde NO se calibra (GCM futuro, sin aforo, análisis precip).
scripts/experiment_basins.py. rainflow split-sample parse: regex 'val [AB].*?: ([0-9.]+)'.

## Paridad QM paramétrico vs SciPy (2026-06-19) — `docs/parity.md`
Cierra la validación externa de TODOS los métodos QM: paramétrico normal
(dif 1e-8, mismo estimador) y gamma mixta (dif 7e-11 — el MLE Thom+Newton +
funciones especiales propias convergen al punto de scipy). scripts/parity_parametric.py.
CI actions actualizadas a Node24 (checkout@v5, setup-python@v6).

## GCMs crudos ESGF/Pangeo (2026-06-19) — `docs/gcm-validation.md` §crudos
Cierra la limitación: GCMs CMIP6 *crudos* (~200-300 km, sin downscaling) del
archivo público Pangeo CMIP6 (Google Cloud, zarr, anon, sin auth) —
IPSL-CM6A-LR, MPI-ESM1-2-LR, CanESM5. Sesgo estructural extremo: IPSL
sobreestima precip 3.6× (1055 vs 291 mm/año, 68% días húmedos vs 10%, KS
crudo 0.675 = el mayor del proyecto); CanESM drizzle severo (KS 0.595); MPI
acierta el total (KS 0.146). QM los corrige TODOS a KS<0.03. Gradiente
resolución→sesgo confirmado: HighResMIP-XR ~10km (KS 0.059) < ERA5 ~25km <
MPI crudo ~200km (0.146). scripts/fetch_gcm_raw.py + experiment_gcm_raw.py.
Acceso Pangeo: catálogo storage.googleapis.com/cmip6/pangeo-cmip6.csv,
xr.open_zarr(store, storage_options={"token":"anon"}). Deps: gcsfs, zarr.

## WASM (2026-06-14) — patrón multi-target COMPLETO
`crates/downscale-wasm` (wasm-bindgen, convención surtgis-wasm): expone
QuantileMapping, QuantileDeltaMapping y métricas (rmse/ksStatistic/meanBias)
a JS; series como Float64Array. Binario ~74 KB. Demo en navegador
`www/index.html` (genera clima sintético + sesgo, corrige con EQM, grafica
las 3 CDFs empíricas + métricas raw vs corregido en canvas puro, sin libs).
Verificada por screenshot: KS 0.287→0.001, sesgo 2.98→0.00. Build:
`wasm-pack build --target web --out-dir pkg crates/downscale-wasm` (pkg/
gitignoreado). CI: job `wasm` con wasm-pack. **Superficies: core+CLI+Python+WASM.**

## Próximos pasos al retomar
1. **Software paper EMS** (próximo gran hito): outline calibrado con
   `/paper-review-ems`; figuras (paridad vs xsdba, caso Quinta Normal,
   tabla de predictores, performance, cadena hazard, demo WASM); draft.
   Todo el material ya existe en docs/.
2. Pulido restante menor: paridad QM paramétrico vs xsdba/scipy; actualizar
   GH actions a Node24.
3. v0.2 extensiones: MBCn multivariado iterativo; QDM por ventanas;
   forzantes multi-sitio para rainflow semi-distribuido; validación con GCM
   real CMIP6 (Open-Meteo Climate API).
