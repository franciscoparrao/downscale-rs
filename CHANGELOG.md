# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- `docs/basins.md` regenerated with hourly ERA5 aggregated over the 12–12 UTC
  observation day, which CR2MET also follows. `scripts/experiment_basins.py`
  reads the rainflow location from `RAINFLOW_HOME`.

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
