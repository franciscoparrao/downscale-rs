# Figures

`make` (or `python figNN_name.py`) writes each figure to `out/` as a vector
PDF and a 300-dpi PNG preview. Style, colours and column widths (Elsevier:
90 / 140 / 190 mm) live in `style.py`; one colour per entity is reused in
every figure (`METHOD_COLOR`, `PERIOD_COLOR`).

| Figure | Script | Input | Produced by |
|---|---|---|---|
| 1 Architecture | `fig01_architecture.py` | — (diagram) | written as SVG, converted to PDF with PyMuPDF |
| 2 Parity | `fig02_parity.py` | `data/parity/*.csv` | `scripts/parity_quinta_normal.py` |
| 3 Daily window | `fig03_window.py` | `paper/results/window_sweep.csv` | `scripts/era5_window.py --sweep` |
| 4 Reverse split | `fig04_reverse_split.py` | `reverse_split.csv`, `reverse_split_1950.csv`, `obs_era5_ratio_by_period.csv` | `cargo run --release -p downscale-core --example paper_sensitivity`; `scripts/diagnose_era5_break.py` |
| 5 Stations | `fig05_stations.py` | `multistation.csv` | `scripts/experiment_multistation.py` |
| 6 GCMs | `fig06_gcm.py` | `gcm_highres.csv`, `gcm_raw.csv` | `scripts/experiment_gcm.py`, `scripts/experiment_gcm_raw.py` |
| 7 Grid | `fig07_grid.py` | `grid_case.npz` | `scripts/experiment_grid.py` |

Figure 1 is a diagram, written as SVG (`out/fig01_architecture.svg`, editable
in Inkscape) and converted to PDF with PyMuPDF; its text uses the PDF base
Helvetica.

## Font

Text is set in Liberation Sans, which is metric-compatible with Arial. The
font files are not versioned. To install them next to the scripts:

```sh
mkdir -p fonts && cd fonts
curl -sL -o lib.tar.gz https://github.com/liberationfonts/liberation-fonts/files/7261482/liberation-fonts-ttf-2.1.5.tar.gz
tar -xzf lib.tar.gz --strip-components=1 --wildcards '*LiberationSans-*.ttf' && rm lib.tar.gz
```

Without them matplotlib falls back to Arial, Helvetica or DejaVu Sans.

## Dependencies

`matplotlib`, `numpy`, `pandas`, `cmocean`; `pymupdf` for Fig. 1.
