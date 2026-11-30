#!/usr/bin/env python3
"""Escalamiento de la corrección de grillas: downscale-rs vs xsdba.

El benchmark puntual (`benchmark_vs_python.py`) mide una sola serie, donde
el costo fijo del stack xarray domina. Aquí se mide cómo escala cada
implementación con el número de celdas, que es el caso donde xarray/dask
está diseñado para rendir.

Campo sintético `[time, cell]` de precipitación (gamma con masa en cero),
`N_TIME` pasos; cada implementación calibra con (obs, modelo) y aplica la
corrección a la misma serie del modelo, de modo que las tres hacen el mismo
trabajo. EQM multiplicativo, 100 cuantiles. Tres configuraciones:

- `downscale-rs`: `correct_grid` (núcleo Rust, 1 hilo).
- `xsdba (numpy)`: arreglos en memoria, sin dask.
- `xsdba (dask, 4 hilos)`: celdas en bloques, planificador de hilos.

Ejecutar con tope de recursos, por ejemplo:

    correr --cpu 4 .venv/bin/python scripts/benchmark_grid.py

Escribe `paper/results/benchmark_grid.csv`.
"""

import os
import platform
import statistics as stats
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

import downscale_rs as ds

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
N_TIME = 10_000
NQ = 100
CELLS = [int(c) for c in os.environ.get("BENCH_CELLS", "1,16,256,4096").split(",")]
DASK_THREADS = 4
SEED = 20261130


def field(rng, n_cells, wet_frac, scale):
    wet = rng.random((N_TIME, n_cells)) < wet_frac
    return np.where(wet, rng.gamma(0.7, scale, (N_TIME, n_cells)), 0.0)


def as_da(a):
    t = pd.date_range("1980-01-01", periods=a.shape[0], freq="D")
    da = xr.DataArray(a, dims=("time", "cell"), coords={"time": t}, name="pr")
    da.attrs["units"] = "mm/d"
    return da


def timeit(fn, reps):
    fn()  # calentamiento
    samples = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - t0)
    return stats.median(samples), min(samples), max(samples)


def main():
    import dask
    import xsdba

    rng = np.random.default_rng(SEED)
    print(f"{platform.processor() or platform.machine()} · {os.cpu_count()} CPU lógicas · "
          f"N_TIME={N_TIME} · {NQ} cuantiles · dask con {DASK_THREADS} hilos")
    print(f"\n{'celdas':>7} {'implementación':<22} {'mediana':>10} {'mín':>9} {'máx':>9} "
          f"{'vs rust':>9} {'µs/celda':>10}")
    rows = []
    for n in CELLS:
        obs = field(rng, n, 0.10, 8.0)
        hist = field(rng, n, 0.25, 6.0)
        ref_da, hist_da = as_da(obs), as_da(hist)
        # un bloque por hilo: el reparto que menos overhead agrega
        chunk = {"time": -1, "cell": -(-n // DASK_THREADS)}
        ref_dk, hist_dk = (d.chunk(chunk) for d in (ref_da, hist_da))

        def rust():
            return ds.correct_grid(obs, hist, n_quantiles=NQ, kind="mult", nodes="midpoint")

        def xs_numpy():
            eqm = xsdba.EmpiricalQuantileMapping.train(ref_da, hist_da, nquantiles=NQ,
                                                       kind="*", group="time")
            return eqm.adjust(hist_da, interp="linear", extrapolation="constant").values

        def xs_dask():
            with dask.config.set(scheduler="threads", num_workers=DASK_THREADS):
                eqm = xsdba.EmpiricalQuantileMapping.train(ref_dk, hist_dk, nquantiles=NQ,
                                                           kind="*", group="time")
                return eqm.adjust(hist_dk, interp="linear", extrapolation="constant").values

        reps = 5 if n <= 256 else 3
        base = None
        for name, fn in [("downscale-rs (1 hilo)", rust), ("xsdba (numpy)", xs_numpy),
                         (f"xsdba (dask, {DASK_THREADS} hilos)", xs_dask)]:
            med, lo, hi = timeit(fn, reps)
            base = base or med
            print(f"{n:>7} {name:<22} {med * 1e3:>8.1f}ms {lo * 1e3:>7.1f}ms {hi * 1e3:>7.1f}ms "
                  f"{med / base:>8.1f}× {med / n * 1e6:>10.0f}")
            rows.append((n, name, med, lo, hi, med / base))

    out = ROOT / "paper" / "results" / "benchmark_grid.csv"
    pd.DataFrame(rows, columns=["cells", "implementation", "median_s", "min_s", "max_s",
                                "ratio_vs_rust"]).to_csv(out, index=False, float_format="%.5f")
    print(f"\nescrito {out}")


if __name__ == "__main__":
    main()
