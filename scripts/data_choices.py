#!/usr/bin/env python3
"""Two controlled checks of the data choices behind the paper's diagnostics.

1. Window effect. Same station (Quinta Normal), same model (pure ERA5), same
   period (1979–2018) and split (70/30); only the daily accumulation window
   changes: the API's default daily aggregate (hour stamps 00–23 UTC) versus
   the station's observation day (12–12 UTC). Compares the methods of the
   predictor experiment that use only ERA5 precipitation.

2. Model served by the API. For each station, the hourly precipitation
   downloaded without `models=era5` (cached in data/stations/hourly/mixed_ifs/)
   against the one downloaded with it: largest difference before 2017 and
   annual totals for 2017. For the four basins, the same comparison for
   2-m temperature.

Writes paper/results/window_effect.csv and paper/results/api_model_check.csv.
Needs the hourly caches in data/stations/hourly/ (scripts/era5_window.py).
"""

from pathlib import Path

import numpy as np
import pandas as pd

import downscale_rs as ds
from era5_window import HOURLY, PERIOD_START, STA, STATIONS, daily_window

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "paper" / "results"
CALIB_FRAC = 0.7


def api_daily(h):
    """Daily sum as the API's `daily=precipitation_sum` with timezone=GMT:
    hour stamps 00:00–23:00 of each UTC day."""
    g = h.resample("1D")
    out = g.sum()
    return out[g.count() == 24]


def window_effect():
    h = pd.read_csv(HOURLY / "quinta_normal_pr.csv", parse_dates=["time"],
                    index_col="time")["precipitation"]
    obs = pd.read_csv(STA / "quinta_normal_pr.csv", parse_dates=["date"]).set_index("date")["pr"]
    rows = []
    for label, era in [("API daily (00–24 UTC stamps)", api_daily(h)),
                       ("Observation day (12–12 UTC)", daily_window(h, "sum", 12))]:
        df = pd.concat([obs.rename("obs"), era.rename("pr")], axis=1, sort=True).dropna()
        df = df[df.index >= PERIOD_START]
        doy = df.index.dayofyear.to_numpy()
        df["sin"], df["cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
        n = round(len(df) * CALIB_FRAC)
        cal, val = df.iloc[:n], df.iloc[n:]
        oc, ov = cal.obs.to_numpy(), val.obs.to_numpy()
        corr = np.corrcoef(df.obs, df.pr)[0, 1]
        preds = {"raw ERA5": val.pr.to_numpy(),
                 "EQM": ds.QuantileMapping(oc, cal.pr.to_numpy(), n_quantiles=100,
                                           kind="mult").apply(val.pr.to_numpy())}
        for name, cols in [("regression (pr)", ["pr"]), ("regression (pr+season)", ["pr", "sin", "cos"])]:
            lm = ds.LinearDownscaling(cal[cols].to_numpy(), oc)
            preds[name] = np.maximum(lm.predict(val[cols].to_numpy()), 0.0)
        for k in (10, 1):
            ad = ds.AnalogDownscaling(cal[["pr"]].to_numpy(), oc, k=k)
            preds[f"analogues k={k} (pr)"] = ad.predict(val[["pr"]].to_numpy())
        for name, p in preds.items():
            rows.append((label, len(df), corr, name, ds.rmse(p, ov), ds.ks_statistic(p, ov),
                         ds.mean_bias(p, ov)))
    out = pd.DataFrame(rows, columns=["window", "n_days", "daily_corr", "method", "rmse", "ks",
                                      "mean_bias"])
    out.to_csv(RES / "window_effect.csv", index=False, float_format="%.5f")
    print("Window effect (Quinta Normal, pure ERA5, 1979–2018, split 70/30):")
    print(out.round(4).to_string(index=False))


def api_model():
    rows = []
    for slug, name, *_ in STATIONS:
        f_mixed, f_pure = HOURLY / "mixed_ifs" / f"{slug}_pr.csv", HOURLY / f"{slug}_pr.csv"
        if not f_mixed.exists():
            continue
        a = pd.read_csv(f_mixed, parse_dates=["time"], index_col="time")["precipitation"]
        b = pd.read_csv(f_pure, parse_dates=["time"], index_col="time")["precipitation"]
        j = pd.concat([a.rename("default"), b.rename("era5")], axis=1, sort=True).dropna()
        pre, y17 = j[j.index < "2017-01-01"], j[j.index.year == 2017]
        rows.append((name, (pre.default - pre.era5).abs().max(),
                     (y17.default != y17.era5).mean() * 100, y17.default.sum(), y17.era5.sum()))
    out = pd.DataFrame(rows, columns=["station", "max_abs_diff_before_2017_mm",
                                      "pct_hours_differing_2017", "total_2017_default_mm",
                                      "total_2017_era5_mm"])
    out.to_csv(RES / "api_model_check.csv", index=False, float_format="%.3f")
    print("\nHourly precipitation, API default vs models=era5:")
    print(out.round(2).to_string(index=False))

    rows = []
    for f_mixed in sorted((HOURLY / "mixed_ifs").glob("basin_*.csv")):
        a = pd.read_csv(f_mixed, parse_dates=["time"], index_col="time")["temperature_2m"]
        b = pd.read_csv(HOURLY / f_mixed.name, parse_dates=["time"],
                        index_col="time")["temperature_2m"]
        d = (a - b).dropna()
        pre = d[d.index < "2017-01-01"]
        rows.append((f_mixed.stem.replace("basin_", ""), (pre != 0).mean() * 100,
                     pre.abs().max(), pre.mean()))
    out = pd.DataFrame(rows, columns=["gauge", "pct_hours_differing_before_2017",
                                      "max_abs_diff_before_2017_degC",
                                      "mean_diff_before_2017_degC"])
    out.to_csv(RES / "api_model_check_temperature.csv", index=False, float_format="%.3f")
    print("\nHourly 2-m temperature at the basins, API default vs models=era5:")
    print(out.round(2).to_string(index=False))


if __name__ == "__main__":
    window_effect()
    api_model()
