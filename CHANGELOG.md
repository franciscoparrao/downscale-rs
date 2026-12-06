# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `mbcn_projection`: three-sample MBCn (observations, historical model,
  projected model) with quantile delta mapping as the univariate step, so
  the projection keeps the model's change signal (Cannon 2018). Exposed in
  the Python bindings, returning the corrected historical and projected
  fields. The existing `mbcn` remains as the two-sample form.
- `paper/figures/fig01_architecture.py` (architecture diagram, SVG and PDF) and
  `paper/tables/table1_software.md` (comparison with six open-source
  bias-correction packages, each entry checked against its source).
- `paper/figures/`: publication figures 2–7 (matplotlib, vector PDF), each
  regenerated from the tables in `paper/results/`; the experiment scripts
  now write those tables.
- `scripts/diagnose_era5_break.py`: observation/ERA5 ratio by period and a
  neighbour comparison for the Coyhaique record.
- `scripts/benchmark_grid.py`: scaling of gridded correction against xsdba
  with and without dask.
- `scripts/parity_mbcn.py`: statistical parity of MBCn against `xsdba.MBCn`.
- Reverse-split experiment restricted to 1979–2018 in the
  `paper_sensitivity` example, with the full 1950–2018 record kept as a
  diagnostic.

### Changed

- Performance figures re-measured on 2026-12-06 with the 1979–2018 case and
  an idle machine; `scripts/benchmark_vs_python.py` and
  `scripts/collect_microbench.py` write CSV, and the tables in
  `docs/performance.md` are generated from them. Fixed `scripts/docs_tables.py`
  swallowing the text after an empty table block.
- `scripts/fetch_gcm.py` requests the HighResMIP output without the Open-Meteo
  climate service's default adjustment towards ERA5-Land
  (`disable_bias_correction=true`); the previous download was already
  corrected. `docs/gcm-validation.md` and Fig. 6 were rewritten: the claim
  that bias decreases with resolution is withdrawn, and CMIP6 resolutions are
  now the nominal ones from the model metadata.
- All station-paired experiments now use pure ERA5 (`models=era5`; the
  archive API otherwise blends models and returns ECMWF IFS from 2017),
  aggregated over the 12–12 UTC observation day, for 1979–2018. ERA5 shows
  a level shift in 1979 at several stations. Every figure in `docs/` was
  regenerated.
- The hourly ERA5 aggregation now accounts for the API stamping each
  precipitation value with the end of its accumulation hour, so the
  12–12 UTC window uses stamps 13:00 to 12:00 (it previously summed
  11:00–11:00 UTC). Figures change in the third decimal.
- Every table in `docs/` is generated from `paper/results/*.csv` by
  `scripts/docs_tables.py`; `--check` fails when a table is stale. The
  parity, predictor, multivariate and basin experiments now write CSV.
- `docs/basins.md`: `scripts/experiment_basins.py` reads the rainflow
  location from `RAINFLOW_HOME`; CR2MET follows the same 12–12 UTC day.
- `docs/performance.md`: the 74–156× gap against xsdba is fixed xarray
  overhead on a single series; on grids the single-threaded engine is about
  3.5× faster.
- `scripts/experiment_mbcn.py` and `scripts/parity_mbcn.py` use the
  three-sample form.

## [0.1.0] - 2026-11-27

First public release.

### Added

- **Bias correction** (`downscale-core`): empirical quantile mapping
  (additive and multiplicative, endpoint or midpoint nodes), parametric
  quantile mapping (normal, and mixed gamma with a point mass at zero),
  quantile delta mapping (Cannon et al. 2015) including a windowed variant,
  delta change, and wet-day threshold adaptation.
- **Multivariate correction**: Schaake shuffle (Clark et al. 2004) and MBCn
  (Cannon 2018), deterministic for a given seed.
- **Statistical downscaling**: analogs (standardised k-NN on an exact k-d
  tree) and multiple linear regression.
- **Gridded correction**: per-cell correction of `[time, cell]` fields with a
  missing-data mask.
- **Validation**: temporal split with raw-versus-corrected baselines; RMSE,
  mean bias, two-sample KS and quantile bias.
- **Forcing interface**: validated contiguous daily series, alignment to the
  common period, area-weighted averaging of several sites, Hargreaves PET,
  and the canonical wide CSV consumed by rainfall-runoff models.
- **Command-line tool** (`downscale`): `validate`, `correct`, `analog`,
  `regress`, `forcing` and `areal` subcommands over CSV series.
- **Python bindings** (`downscale_rs`, PyO3 + NumPy) mirroring the Rust API.
- **WebAssembly bindings** and a dependency-free browser demo.
- **Numerical parity** checks against xsdba (EQM and QDM), a NumPy
  replication, and SciPy (parametric mapping), documented in
  `docs/parity.md` and reproducible with `scripts/parity_quinta_normal.py`.
- **Evaluation material** in `docs/`: nine stations along Chile's climate
  gradient, CMIP6 GCMs (HighResMIP and raw), synoptic predictors,
  multivariate correction, gridded correction, performance benchmarks, and
  sensitivity, block-bootstrap and reverse-split experiments.

### Notes

- Reanalysis series paired with Chilean stations are aggregated from hourly
  ERA5 over the 12–12 UTC observation day (`scripts/era5_window.py`).
- The hydrological chain in `docs/basins.md` still uses 00 UTC daily
  aggregates and is flagged as pending regeneration.
- The Python bindings build against PyO3 0.30 (CPython 3.9 to 3.14).

[0.1.0]: https://github.com/franciscoparrao/downscale-rs/releases/tag/v0.1.0
