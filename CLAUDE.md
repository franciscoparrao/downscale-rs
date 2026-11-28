# downscale-rs — Downscaling estadístico y bias correction de clima en Rust

> **Estado:** MVP en desarrollo. Creado 2026-06-10; primer código 2026-06-10.
> Familia de motores Rust del autor: SurtGIS, Hydroflux, Smelt, Anvil, Cantus, Criterium.
> Doc madre: `~/proyectos/ideas-motores-rust.md` (idea C2).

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

## Robustez para el paper y día de observación (2026-11-27)
**Gotcha crítico — ventana diaria de ERA5.** Las estaciones CR2 reportan el
día pluviométrico de 12 a 12 UTC. Toda serie ERA5 que se paree con ellas se
construye desde el horario con `scripts/era5_window.py` (suma 12–12 UTC,
etiquetada con el día de inicio; caché en `data/stations/hourly/`). Nunca
usar el agregado `daily=` de Open-Meteo: corta a las 0 h UTC. Correlación
diaria obs–ERA5 en Quinta Normal: 0.689 (12–12 UTC) vs 0.605 (día Santiago)
vs 0.526 (GMT); el máximo está en 12 UTC en 8 de 9 estaciones
(`docs/multistation.md`). Cambia las métricas puntuales (RMSE del EQM
3.07 → 2.10), casi nada las distribucionales. Todas las cifras de docs/ se
regeneraron con esta ventana, salvo:
- CR2MET (cuencas CAMELS-CL) también calza con 12–12 UTC (corr 0.92–0.93
  vs 0.73 a 0 h en las pluviales); `docs/basins.md` regenerado 2026-11-28.
  rainflow ya no está en `~/proyectos`: respaldo en
  `~/copias/proyectos/rainflow-2026-11-26.tar.zst` (incluye CAMELS-CL);
  extraer, compilar y pasar la ruta con `RAINFLOW_HOME`.
- `docs/grid.md`: GCM vs ERA5, solo distribucional; no se tocó.
- `data/era5_quinta_normal_{pr,pet,tmean}.csv` y `data/stations/gmt/` son
  las descargas antiguas (día Santiago y GMT); obsoletas.

`examples/paper_sensitivity.rs` (cargo example, determinista, salidas en
`paper/results/*.csv`). Hallazgos que cambian afirmaciones previas:
- **Split inverso 50/50**: el sesgo residual del EQM es antisimétrico al
  invertir el sentido (Santiago +12.2 % / −12.3 %; Coyhaique +37.5 / −28.1).
  La obs cae 9–17 % entre períodos y ERA5 <±5 %: el sesgo del modelo no es
  estacionario. **QDM deja el mismo sesgo medio** (preserva la señal del
  modelo, que es la que falla); solo mejora el KS en el sur. No escribir
  "motiva QDM". Causa abierta: megasequía que ERA5 no reproduce o
  inhomogeneidad de estaciones (revisar Coyhaique).
- **Hiperárido**: con 100 cuantiles el EQM anula la lluvia en Arica (−100 %)
  con KS 0.003. Regla: n_quantiles > 1 / fracción de días húmedos. El KS
  solo no valida en climas áridos.
- **Sensibilidad** (Quinta Normal): estable desde 100 cuantiles y para
  fracción de calibración 0.4–0.8; bootstrap de bloques KS corregido
  0.018 [0.010, 0.030], sesgo corregido no distinguible de cero.
- **Entorno Python**: `.venv` (Python 3.14) con bindings vía
  `../../.venv/bin/maturin develop --release` desde `crates/downscale-python`
  (PyO3/numpy 0.30 desde el release v0.1.0; con 0.23 el CI se rompió cuando
  `ubuntu-latest` pasó a Python 3.14); xsdba 0.8.0 y python-cmethods
  instalados. `cargo` está en `~/.cargo/bin` (fuera del PATH).
  `parity_quinta_normal.py` imprime ahora todas las cifras de parity.md.
- Outline del paper y vacíos por cerrar: `paper/outline.workbook.md`.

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
