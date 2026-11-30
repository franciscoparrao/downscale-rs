#!/usr/bin/env python3
"""Diagnóstico del cambio entre períodos: ¿estaciones o reanálisis?

1. Razón de totales observación/ERA5 por período en las 9 estaciones. Un
   cambio de nivel en la misma fecha en estaciones independientes apunta al
   reanálisis; uno aislado, a la estación.
2. Registro de Coyhaique (DMC 450004) frente a estaciones vecinas del
   archivo CR2 y a ERA5, por totales anuales.

Escribe `paper/results/obs_era5_ratio_by_period.csv` y
`paper/results/coyhaique_annual_neighbors.csv`.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from era5_window import STA, STATIONS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "results"
CR2 = ROOT / "data" / "raw" / "cr2_prDaily_2018" / "cr2_prDaily_2018.txt"
PERIODS = [(1950, 1959), (1960, 1969), (1970, 1978), (1979, 1989), (1990, 1999),
           (2000, 2009), (2010, 2018)]
NEIGHBOURS = {"450004": "Coyhaique", "450001": "Puerto Aysén", "450005": "Balmaceda"}


def ratios():
    print("Razón obs/ERA5 (totales) por período:")
    print(f"{'estación':<14}" + "".join(f"{a}-{str(b)[2:]}".rjust(9) for a, b in PERIODS))
    rows = []
    for slug, name, *_ in STATIONS:
        o = pd.read_csv(STA / f"{slug}_pr.csv", parse_dates=["date"]).set_index("date")["pr"]
        e = pd.read_csv(STA / f"{slug}_era5.csv", parse_dates=["date"]).set_index("date")["pr"]
        j = pd.concat([o, e], axis=1, sort=True).dropna()
        j.columns = ["o", "e"]
        v = []
        for a, b in PERIODS:
            s = j[(j.index.year >= a) & (j.index.year <= b)]
            v.append(s.o.sum() / s.e.sum() if len(s) > 1500 else np.nan)
        rows.append([name, *v])
        print(f"{name:<14}" + "".join(f"{x:>9.2f}" for x in v))
    pd.DataFrame(rows, columns=["station"] + [f"{a}-{b}" for a, b in PERIODS]).to_csv(
        OUT / "obs_era5_ratio_by_period.csv", index=False, float_format="%.3f")


def coyhaique():
    codes = CR2.open().readline().strip().split(",")
    cols = {next(i for i, c in enumerate(codes) if c.lstrip("0") == k): v
            for k, v in NEIGHBOURS.items()}
    idx = sorted(cols)
    df = pd.read_csv(CR2, skiprows=15, header=None, usecols=[0] + idx, na_values=[-9999])
    df.columns = ["date"] + [cols[i] for i in idx]
    df["date"] = pd.to_datetime(df["date"])
    df = df[df.date >= "1950-01-01"].set_index("date")
    df["ERA5 (Coyhaique)"] = pd.read_csv(
        STA / "coyhaique_era5.csv", parse_dates=["date"]).set_index("date")["pr"]

    def annual(s):  # total anual; años con menos de 330 días válidos se descartan
        g = s.groupby(s.index.year)
        a = g.mean() * 365.25
        a[g.count() < 330] = np.nan
        return a

    a = pd.DataFrame({k: annual(df[k]) for k in df.columns}).loc[1952:2017]
    a.to_csv(OUT / "coyhaique_annual_neighbors.csv", float_format="%.1f")
    print("\nCoyhaique y vecinas, media anual (mm) por período:")
    for lo, hi in [(1952, 1969), (1970, 1978), (1979, 1999), (2000, 2017)]:
        print(f"  {lo}-{hi}: " + "  ".join(f"{k} {v:.0f}" for k, v in a.loc[lo:hi].mean().items()))
    for ref in ["Balmaceda", "Puerto Aysén", "ERA5 (Coyhaique)"]:
        r = a["Coyhaique"] / a[ref]
        print(f"  razón Coyhaique/{ref}: 1952-69 {r.loc[:1969].mean():.2f} · "
              f"1970-78 {r.loc[1970:1978].mean():.2f} · 1979-2017 {r.loc[1979:].mean():.2f}")
    r = a["Balmaceda"] / a["ERA5 (Coyhaique)"]
    print(f"  razón Balmaceda/ERA5: 1952-69 {r.loc[:1969].mean():.2f} · "
          f"1970-78 {r.loc[1970:1978].mean():.2f} · 1979-2017 {r.loc[1979:].mean():.2f}")


if __name__ == "__main__":
    ratios()
    coyhaique()
