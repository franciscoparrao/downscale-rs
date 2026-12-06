# Table 1 — Open-source bias-correction software

Draft for the paper (English, as it will appear). Every entry was checked on
2026-12-04 (BiasAdjustCXX and climQMBC on 2026-12-06) against the source named in the last section; nothing comes from
memory. Methods are those exposed by the package's public interface, not
everything that can be assembled from it.

| Package | Language | Runtime dependencies | Univariate methods | Multivariate methods | Statistical downscaling | Interfaces | License |
|---|---|---|---|---|---|---|---|
| **downscale-rs 0.1.0** | Rust | 1 (`thiserror`) | EQM; parametric QM (normal, mixed gamma); QDM, also by windows; delta change; wet-day threshold adaptation | Schaake shuffle; MBCn, two- and three-sample | Analogues (exact k-d tree); linear regression | Rust library, CLI, Python, WebAssembly | MIT or Apache-2.0 |
| xsdba 0.8.0 | Python | 17, incl. xarray, dask, numba, scipy, statsmodels | EQM; DQM; QDM; scaling; variance scaling; LOCI; extreme values | MBCn; N-pdf transform; principal components; OTC; dOTC | — | Python (xarray), CLI | Apache-2.0 |
| python-cmethods 2.3.2 | Python | 5, incl. xarray, netCDF4 | Linear scaling; variance scaling; delta method; QM; DQM; QDM | — | — | Python (xarray), CLI | GPL-3.0-or-later |
| ibicus 1.3.1 | Python | 9, incl. numpy, scipy, pandas, statsmodels, scikit-learn | Linear scaling; delta change; QM; QDM; ECDFM; scaled distribution matching (SDM); CDF-t; ISIMIP3BASD | — (multivariate evaluation only) | — | Python (NumPy) | Apache-2.0 |
| SBCK 1.4.2 | Python with compiled extensions | 3 (numpy, scipy, POT) | QDM; CDF-t; classic methods | OTC; dOTC; R2D2; MBCn; MRec; ECBC; TSMBC | — | Python | GPL-3.0-or-later |
| qmap 1.0-6 | R | 1 (`fitdistrplus`) | Empirical QM; robust empirical QM; parametric distributions (Bernoulli–gamma, –exponential, –log-normal, –Weibull); parametric transfer functions; smoothing splines | — | — | R | GPL (≥ 2) |
| MBC 0.10-8 | R | 3 (Matrix, energy, FNN) | QDM | MBCp; MBCr; MBCn; R2D2; Monge–Kantorovich rescaling | — | R | GPL-2 |
| BiasAdjustCXX (v1.8.1 in its article) | C++ | NetCDF-4 C++ library | Linear scaling; variance scaling; delta method; QM; QDM | — | — | CLI on NetCDF files, multi-threaded | GPL-3.0 |
| climQMBC 1.1.0 | Python, R, MATLAB | not stated | QM; DQM; QDM; UQM; SDM (scaled distribution mapping) | — | — | Python, R, MATLAB | not stated |

EQM, empirical quantile mapping; DQM, detrended quantile mapping; QDM,
quantile delta mapping; ECDFM, equidistant CDF matching; CDF-t, CDF
transform; OTC/dOTC, (dynamical) optimal transport correction; R2D2, rank
resampling for distributions and dependences; MBCp/MBCr/MBCn, multivariate
bias correction with Pearson correlation, rank correlation and the
N-dimensional pdf transform. Dependency counts are direct runtime
requirements (Python `Requires-Dist`, R `Depends` excluding R itself).

## Sources (checked 2026-12-04)

| Package | What was read |
|---|---|
| downscale-rs | `Cargo.toml` of `downscale-core`; `crates/*` |
| xsdba | Installed package 0.8.0: metadata (license, requires, entry points) and the adjustment classes in `xsdba.adjustment` |
| python-cmethods | Installed package 2.3.2: metadata and the functions in `cmethods.scaling` and `cmethods.distribution` |
| ibicus | Wheel 1.3.1 from PyPI, read without installing: `METADATA` and `ibicus/debias/__init__.py`; PyPI page and documentation for the license |
| SBCK | PyPI JSON API for 1.4.2: license, `requires_dist`, platform-specific wheels, and the method list in the project description |
| qmap | CRAN page (version, license, `Depends`, `NeedsCompilation: no`) and source tarball 1.0-6 (`NAMESPACE`, `R/`; no `src/`) |
| MBC | CRAN page (version, license, `Depends`, method list) and source file `R/MBC-QDM.R` (defines `QDM` and `MBCn`) |
| BiasAdjustCXX | GitHub README and repository page (2026-12-06): license, language, methods, NetCDF I/O, `--processes` option; SoftwareX article via Crossref |
| climQMBC | GitHub README (2026-12-06): languages, methods, version; EGUsphere preprint via Crossref. No license file in the repository |

## Caveats

- "Classic methods" for SBCK is the package's own wording; its description
  does not list them.
- SBCK's implementation language beyond Python is inferred from its
  platform-specific wheels (compiled code), not from a statement.
- The table says nothing about speed or correctness; those are in the
  paper's benchmark and parity sections, which only cover xsdba and
  python-cmethods. BiasAdjustCXX, a compiled and multi-threaded tool, was
  not benchmarked.
- climQMBC has no license file in its repository.
