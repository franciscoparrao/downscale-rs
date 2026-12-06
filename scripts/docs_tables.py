#!/usr/bin/env python3
"""Rellena las tablas de `docs/*.md` desde los CSV de `paper/results/`.

Cada tabla generada vive entre dos marcadores:

    <!-- table:NOMBRE -->
    | ... |
    <!-- /table -->

El script reemplaza lo que hay entre ellos con la salida del renderizador
NOMBRE. Así ninguna cifra de esas tablas se transcribe a mano: se corre el
experimento, que escribe su CSV, y luego

    python scripts/docs_tables.py           # reescribe los docs
    python scripts/docs_tables.py --check   # falla si algún doc está desactualizado

Las cifras citadas en la prosa de los docs no se generan: hay que revisarlas
contra estas tablas.
"""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "paper" / "results"
DOCS = ROOT / "docs"
EXCLUDE_ARID = ["Arica", "Antofagasta"]  # el total corregido colapsa con 100 cuantiles


def f(x, nd=3, sign=False, pct=False):
    """Número con signo menos tipográfico; '—' si falta."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    s = s.replace("-", "−")
    return s + (" %" if pct else "")


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def csv(name, **kw):
    return pd.read_csv(RES / name, **kw)


def by_lat(df):
    return df.sort_values("lat", ascending=False)


# ---------------------------------------------------------------- multistation

def window_sweep():
    d = csv("window_sweep.csv")
    hours = list(range(0, 25, 4))
    rows = []
    for st, g in by_lat(d).groupby("station", sort=False):
        g = g.set_index("start_hour_utc")["corr"]
        rows.append([st] + [f(g[h]) for h in hours] + [int(g.idxmax())])
    return table(["Estación"] + [f"{h} h" for h in hours] + ["Máximo (h)"], rows)


def ratio_by_period():
    d = csv("obs_era5_ratio_by_period.csv")
    d = d[~d.station.isin(EXCLUDE_ARID)]
    cols = [c for c in d.columns if c != "station"]
    head = ["Estación"] + [c.replace("-", "–")[:5] + c[7:] for c in cols]
    return table(head, [[r.station] + [f(r[c], 2) for c in cols] for _, r in d.iterrows()])


def multistation_results():
    d = by_lat(csv("multistation.csv"))
    rows = [[r.station, r.regime, f(r.lat, 1), f"{r.obs_mm_year:.0f}", f(r.wet_pct_obs, 1, pct=True),
             f(r.ks_raw), f(r.ks_cor), f(r.bias_raw, 3, True), f(r.bias_cor, 3, True)]
            for _, r in d.iterrows()]
    return table(["Estación", "Régimen", "lat", "mm/año", "días húm.", "KS crudo", "KS corr",
                  "sesgo crudo", "sesgo corr"], rows)


def _reverse(name):
    d = csv(name)
    d = by_lat(d[~d.station.isin(EXCLUDE_ARID)])
    sentido = {"directo": "directo", "inverso": "inverso"}
    rows = [[r.station, sentido[r.direction], f(r.obs_change_pct, 1, True, True),
             f(r.model_change_pct, 1, True, True), f(r.ks_eqm), f(r.bias_eqm_pct, 1, True, True),
             f(r.bias_qdm_pct, 1, True, True)] for _, r in d.iterrows()]
    return table(["Estación", "Sentido", "Δ obs", "Δ ERA5", "KS EQM", "Sesgo EQM", "Sesgo QDM"],
                 rows)


def reverse_split_1950():
    return _reverse("reverse_split_1950.csv")


def reverse_split_1979():
    return _reverse("reverse_split.csv")


def arid():
    d = csv("arid_quantile_resolution.csv")
    rows = [[r.station, f(r.wet_pct_obs, 2, pct=True), int(r.n_quantiles), f(r.ks, 4),
             f(r.bias_pct, 1, True, True), f(r.wet_pct_cor, 2, pct=True)] for _, r in d.iterrows()]
    return table(["Estación", "Días húmedos obs", "Cuantiles", "KS", "Sesgo del total",
                  "Días húmedos corr"], rows)


def sensitivity_quantiles():
    d = csv("sensitivity_quantiles.csv").pivot(index="n_quantiles", columns="nodes")
    rows = [[n, f(d.loc[n, ("ks", "endpoints")], 4), f(d.loc[n, ("ks", "midpoint")], 4),
             f(d.loc[n, ("mean_bias", "endpoints")], 3, True),
             f(d.loc[n, ("mean_bias", "midpoint")], 3, True)] for n in d.index]
    return table(["Cuantiles", "KS, endpoints", "KS, midpoint", "Sesgo, endpoints (mm/d)",
                  "Sesgo, midpoint (mm/d)"], rows)


def sensitivity_split():
    d = csv("sensitivity_split.csv")
    rows = [[f(r.calib_frac, 1), int(r.n_val), f(r.ks_raw, 4), f(r.ks_cor, 4),
             f(r.bias_raw, 3, True), f(r.bias_cor, 3, True)] for _, r in d.iterrows()]
    return table(["Fracción de calibración", "Días de validación", "KS crudo", "KS corregido",
                  "Sesgo crudo (mm/d)", "Sesgo corregido (mm/d)"], rows)


def bootstrap():
    d = csv("bootstrap_quinta_normal.csv").set_index("statistic")
    names = {"ks_raw": "KS crudo", "ks_corrected": "KS corregido",
             "ks_reduction": "Reducción del KS", "bias_raw": "Sesgo crudo (mm/d)",
             "bias_corrected": "Sesgo corregido (mm/d)"}
    rows = [[names[k], f(r.point, 3, k.startswith("bias")), f"[{f(r.ci_low, 3, k.startswith('bias'))}, "
             f"{f(r.ci_high, 3, k.startswith('bias'))}]"] for k, r in d.iterrows()]
    return table(["Estadístico", "Valor", "IC 95 %"], rows)


# ---------------------------------------------------------------- parity

def parity_quality():
    d = csv("parity_quality.csv").set_index("series")
    names = [("raw", "raw ERA5"), ("rust", "**rust**"), ("xsdba", "xclim/xsdba"),
             ("cmethods", "cmethods"), ("obs", "obs")]
    rows = [[lab, f(d.loc[k, "ks"], 4), f(d.loc[k, "mean_bias"], 3, True), f(d.loc[k, "p95"], 2),
             f"{d.loc[k, 'total']:,.0f}".replace(",", " ")] for k, lab in names]
    return table(["Serie", "KS", "Sesgo medio (mm/d)", "P95 (mm)", "Total (mm)"], rows)


def _diff_row(d, key):
    r = d.loc[key]
    return [f(r["median"]), f(r.p90), f(r.p99), f(r.rmsd), f(r["max"], 2)]


def parity_diffs():
    d = csv("parity_diffs.csv").set_index("pair")
    pairs = [("rust-xsdba", "rust vs xsdba"), ("rust-cmethods", "rust vs cmethods"),
             ("xsdba-cmethods", "xsdba vs cmethods")]
    return table(["Par", "mediana \\|Δ\\|", "P90 \\|Δ\\|", "P99 \\|Δ\\|", "RMSD", "max \\|Δ\\|"],
                 [[lab] + _diff_row(d, k) for k, lab in pairs])


def parity_midpoint():
    d = csv("parity_diffs.csv").set_index("pair")
    rows = [["nodos endpoints"] + _diff_row(d, "rust-xsdba")[1:],
            ["**nodos midpoint**"] + _diff_row(d, "rust(midpoint)-xsdba")[1:]]
    return table(["rust vs xsdba", "P90 \\|Δ\\|", "P99 \\|Δ\\|", "RMSD", "max \\|Δ\\|"], rows)


def parity_qdm():
    d = csv("parity_diffs.csv").set_index("pair")
    q = csv("parity_quality.csv").set_index("series")
    t = table(["rust QDM vs xsdba QDM", "mediana \\|Δ\\|", "P90 \\|Δ\\|", "P99 \\|Δ\\|", "RMSD",
               "max \\|Δ\\|"], [[""] + _diff_row(d, "rust QDM-xsdba QDM")])
    return (t + f"\n\nKS contra las observaciones del holdout: **rust "
            f"{f(q.loc['rust QDM', 'ks'], 4)}, xsdba {f(q.loc['xsdba QDM', 'ks'], 4)}**.")


def parity_mbcn():
    d = csv("parity_mbcn.csv")
    get = lambda impl, stat: d[(d.implementation == impl) & (d.stat == stat)].iloc[0]
    o, raw = get("obs", "-"), get("raw", "-")
    rows = [["observado", f(o.pearson, 3, True), f(o.spearman, 3, True), "—", "—", "—",
             f(o.mean_pr), f(o.mean_temp, 2)],
            ["modelo crudo", f(raw.pearson, 3, True), f(raw.spearman, 3, True), f(raw.ks_pr),
             f(raw.ks_temp), f(raw.energy), f(raw.mean_pr), f(raw.mean_temp, 2)]]
    for impl, lab in [("downscale-rs", "**downscale-rs**"), ("xsdba", "xsdba")]:
        m, lo, hi = get(impl, "mean"), get(impl, "min"), get(impl, "max")
        rows.append([f"{lab} (media)", f(m.pearson, 3, True), f(m.spearman, 3, True), f(m.ks_pr),
                     f(m.ks_temp), f(m.energy), f(m.mean_pr), f(m.mean_temp, 2)])
        def span(a, b, sep="–", **kw):
            a, b = f(a, **kw), f(b, **kw)
            return a if a == b else f"{a}{sep}{b}"
        rows.append([f"{impl} (rango)", span(lo.pearson, hi.pearson, " a ", sign=True),
                     span(lo.spearman, hi.spearman, " a ", sign=True), span(lo.ks_pr, hi.ks_pr),
                     span(lo.ks_temp, hi.ks_temp), span(lo.energy, hi.energy), "", ""])
    return table(["", "Pearson pr–temp", "Spearman", "KS pr", "KS temp", "Dist. de energía",
                  "Media pr (mm/d)", "Media temp (°C)"], rows)


# ---------------------------------------------------------------- predictors

def predictors():
    d = csv("predictors.csv")
    order = [("raw ERA5", "-"), ("EQM", "pr"), ("QDM", "pr")]
    for m in ("análogos k=10", "análogos k=1", "regresión"):
        order += [(m, p) for p in ("pr", "pr+season", "synoptic", "all")]
    rows = []
    for m, p in order:
        r = d[(d.method == m) & (d.predictors == p)].iloc[0]
        rows.append([m, "—" if p == "-" else p, f(r.rmse), f(r.ks, 4), f(r.mean_bias, 3, True)])
    r2 = d[d.method == "regresión"].set_index("predictors").r2
    return (table(["método", "predictores", "RMSE (mm)", "KS", "sesgo (mm)"], rows)
            + "\n\n(R² de calibración de la regresión: "
            + ", ".join(f"{p} {r2[p]:.2f}" for p in ("pr", "pr+season", "synoptic", "all")) + ".)")


# ---------------------------------------------------------------- multivariate

MV = [("obs", "observado"), ("raw", "ERA5 crudo"), ("qm", "QM univariado"),
      ("mbcn3", "**MBCn**"), ("mbcn2", "MBCn de dos muestras")]


def multivariate_corr():
    d = csv("multivariate.csv").set_index("method")
    c0 = d.loc["obs", "corr"]
    rows = [[lab, f(d.loc[k, "corr"], 3, True), "—" if k == "obs" else f(abs(d.loc[k, "corr"] - c0))]
            for k, lab in MV]
    return table(["", "corr(pr, temp)", "dist. a obs"], rows)


def multivariate_ks():
    d = csv("multivariate.csv").set_index("method")
    keys = ["raw", "qm", "mbcn3", "mbcn2"]
    return table(["variable", "crudo", "QM univariado", "MBCn", "MBCn de dos muestras"],
                 [[v] + [f(d.loc[k, f"ks_{c}"]) for k in keys]
                  for v, c in [("pr", "pr"), ("temp", "temp")]])


def multivariate_mean():
    d = csv("multivariate.csv").set_index("method")
    return table(["", "pr (mm/d)", "temp (°C)"],
                 [[lab, f(d.loc[k, "mean_pr"]), f(d.loc[k, "mean_temp"], 2)] for k, lab in MV])


# ---------------------------------------------------------------- GCM

GCM_LABEL = {"ERA5": "ERA5 (reanálisis)", "MRI_AGCM3_2_S": "MRI-AGCM3-2-S",
             "EC_Earth3P_HR": "EC-Earth3P-HR", "MPI_ESM1_2_XR": "MPI-ESM1-2-XR",
             "CMCC_CM2_VHR4": "CMCC-CM2-VHR4"}


# Resolución original según la tabla "Data Sources" de
# https://open-meteo.com/en/docs/climate-api (leída 2026-12-05).
GCM_RES = {"ERA5": "0.25°", "MRI_AGCM3_2_S": "20 km", "EC_Earth3P_HR": "29 km",
           "MPI_ESM1_2_XR": "51 km", "CMCC_CM2_VHR4": "30 km"}


def gcm_highres():
    d = csv("gcm_highres.csv")
    obs = d[d.source == "obs"].iloc[0]
    d = d[d.source != "obs"]
    rows = [[GCM_LABEL[r.source], GCM_RES[r.source], f"{r.mm_year_raw:.0f}", f(r.ks_raw),
             f(r.ks_cor), f(r.bias_raw, 3, True), f(r.bias_cor, 3, True),
             f(r.wet_pct_raw, 1, pct=True), f(r.wet_pct_cor, 1, pct=True),
             f(r.change_pct, 1, True, True)] for _, r in d.iterrows()]
    rows.append(["observado", "—", f"{obs.mm_year_raw:.0f}", "—", "—", "—", "—",
                 f(obs.wet_pct_raw, 1, pct=True), "—", f(obs.change_pct, 1, True, True)])
    return table(["Fuente", "resolución", "mm/año crudo", "KS crudo", "KS corr", "sesgo crudo",
                  "sesgo corr", "húmedos crudo", "húmedos corr", "cambio cal→val"], rows)


def gcm_raw():
    d = csv("gcm_raw.csv")
    rows = [[r.model, r.resolution, f"{r.mm_year_raw:.0f}", f"{r.wet_pct_raw:.0f} %", f(r.ks_raw),
             f(r.ks_cor), f(r.bias_raw, 2, True), f(r.bias_cor, 2, True),
             f(r.change_pct, 1, True, True)] for _, r in d.iterrows()]
    return table(["Modelo", "resolución nominal", "mm/año", "días húm.", "KS crudo", "KS corr",
                  "sesgo crudo", "sesgo corr", "cambio cal→val"], rows)


# ---------------------------------------------------------------- basins

SHORT = {"8123001": "Itata", "7330001": "Perquilauquén", "4511002": "Las Ramadas",
         "4703002": "Choapa"}


def basins_window():
    d = csv("basins_window_sweep.csv", dtype={"gauge": str})
    hours = [0, 4, 8, 12, 16, 20]
    var = {"p": "precipitación", "tmean": "temperatura"}
    rows = []
    for (g, v), s in d.groupby(["gauge", "variable"], sort=False):
        s = s.set_index("start_hour_utc")["corr"]
        rows.append([SHORT[g], var[v]] + [f(s[h]) for h in hours] + [int(s.idxmax())])
    return table(["cuenca", "variable"] + [f"{h} h" for h in hours] + ["Máximo (h)"], rows)


def basins_ks():
    d = csv("basins.csv", dtype={"gauge": str})
    return table(["cuenca", "modelo", "ERA5 cruda", "ERA5 corregida"],
                 [[SHORT[r.gauge], r.model.upper() if r.model == "hbv" else "GR4J", f(r.ks_raw),
                   f"**{f(r.ks_cor)}**"] for _, r in d.iterrows()])


def basins_kge():
    d = csv("basins.csv", dtype={"gauge": str})
    return table(["cuenca", "modelo", "CR2MET", "ERA5 cruda", "ERA5 corregida"],
                 [[SHORT[r.gauge], r.model.upper() if r.model == "hbv" else "GR4J",
                   f(r.kge_cr2met), f(r.kge_era5_raw), f(r.kge_era5_cor)] for _, r in d.iterrows()])


# ---------------------------------------------------------------- performance

def _time(sec):
    if sec < 1e-3:
        return f"{sec * 1e6:.0f} µs"
    if sec < 1:
        return f"{sec * 1e3:.2f} ms"
    return f"{sec:.2f} s"


def microbench():
    d = csv("microbench.csv")
    return table(["Operación", "Media", "IC 95 %"],
                 [[r.operation, _time(r.mean_s), f"{_time(r.ci_low_s)} – {_time(r.ci_high_s)}"]
                  for _, r in d.iterrows()])


def benchmark_series():
    d = csv("benchmark_series.csv")
    rows = [[r.method, r.implementation, _time(r.median_s),
             "1.0× (ref.)" if r.implementation == "downscale-rs" else f"{r.ratio_vs_rust:.1f}×"]
            for _, r in d.iterrows()]
    return table(["Método", "Implementación", "Mediana", "Razón"], rows)


def benchmark_grid():
    d = csv("benchmark_grid.csv")
    rows = []
    for n, g in d.groupby("cells", sort=True):
        g = g.set_index("implementation")
        rust = g.loc["downscale-rs (1 hilo)"]
        npy = g.loc["xsdba (numpy)"]
        dk = g.loc[[i for i in g.index if i.startswith("xsdba (dask")][0]]
        rows.append([n, _time(rust.median_s), _time(npy.median_s), _time(dk.median_s),
                     f"{npy.ratio_vs_rust:.1f}×", f"{dk.ratio_vs_rust:.1f}×",
                     f"{rust.median_s / n * 1e3:.2f} ms"])
    return table(["Celdas", "downscale-rs (1 hilo)", "xsdba (numpy)", "xsdba (dask, 4 hilos)",
                  "xsdba numpy / rust", "xsdba dask / rust", "rust por celda"], rows)


RENDER = {fn.__name__: fn for fn in [
    window_sweep, ratio_by_period, multistation_results, reverse_split_1950, reverse_split_1979,
    arid, sensitivity_quantiles, sensitivity_split, bootstrap, parity_quality, parity_diffs,
    parity_midpoint, parity_qdm, parity_mbcn, predictors, multivariate_corr, multivariate_ks,
    multivariate_mean, gcm_highres, gcm_raw, basins_window, basins_ks, basins_kge,
    microbench, benchmark_series, benchmark_grid]}

# El cuerpo puede estar vacío; el cierre se busca en el mismo bloque (sin
# saltar a otro marcador de apertura).
MARK = re.compile(r"(<!-- table:(\w+) -->\n)((?:(?!<!-- table:).)*?)(<!-- /table -->)", re.S)


def main():
    check = "--check" in sys.argv
    stale, seen = [], set()
    for doc in sorted(DOCS.glob("*.md")):
        text = doc.read_text()

        def sub(m):
            seen.add(m.group(2))
            return m.group(1) + RENDER[m.group(2)]() + "\n" + m.group(4)

        new = MARK.sub(sub, text)
        if new != text:
            stale.append(doc.name)
            if not check:
                doc.write_text(new)
    unused = sorted(set(RENDER) - seen)
    if unused:
        print("renderizadores sin marcador en docs/:", ", ".join(unused))
    if check and stale:
        sys.exit("desactualizados: " + ", ".join(stale))
    print(("desactualizados: " if check else "actualizados: ") + (", ".join(stale) or "ninguno"))


if __name__ == "__main__":
    main()
