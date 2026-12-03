#!/usr/bin/env python3
"""Fig. 2 — Numerical parity of empirical quantile mapping across three
implementations (Quinta Normal, 1979–2018, validation period).

Input: data/parity/*.csv, written by scripts/parity_quinta_normal.py.
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from style import DOUBLE, METHOD_COLOR, ROOT, note, panel_label, save, setup_style

PARITY = ROOT / "data" / "parity"
SERIES = [  # (file, key, label, linestyle, linewidth, zorder)
    ("obs_val", "obs", "Observed", "-", 1.6, 2),
    ("model_val", "raw", "Raw ERA5", "-", 1.2, 1),
    ("cmethods_corrected", "cmethods", "cmethods", "-", 1.2, 3),
    ("xclim_corrected", "xsdba", "xsdba", "-", 2.4, 4),
    ("rust_corrected", "downscale-rs", "downscale-rs", "--", 1.1, 5),
]
WET = 0.1


def main():
    setup_style()
    data = {k: pd.read_csv(PARITY / f"{f}.csv")["value"].to_numpy() for f, k, *_ in SERIES}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(DOUBLE, DOUBLE * 0.40),
                                   gridspec_kw={"wspace": 0.30})

    # (a) Lower part of the empirical CDF: where wet-day frequency shows.
    x = np.linspace(0, 6, 601)
    for f, key, label, ls, lw, z in SERIES:
        v = np.sort(data[key])
        ax1.plot(x, np.searchsorted(v, x, side="right") / len(v), ls=ls, lw=lw,
                 color=METHOD_COLOR[key], label=label, zorder=z)
    ax1.set_xlim(0, 6)
    ax1.set_ylim(0.70, 1.0)
    ax1.set_xlabel("Daily precipitation (mm)")
    ax1.set_ylabel("Cumulative probability")
    dry = {k: np.mean(data[k] < WET) for k in data}
    note(ax1, f"cmethods keeps the raw dry-day\nfraction ({dry['cmethods']:.2f} vs {dry['obs']:.2f} observed)",
         xy=(0.35, dry["cmethods"] + 0.012), xytext=(1.5, 0.745))
    panel_label(ax1, "a")

    # (b) Upper tail: quantile–quantile against observations.
    p = np.concatenate([np.linspace(0.90, 0.99, 19), np.linspace(0.991, 0.999, 9)])
    qo = np.quantile(data["obs"], p)
    for f, key, label, ls, lw, z in SERIES[1:]:
        ax2.plot(qo, np.quantile(data[key], p), ls=ls, lw=lw, color=METHOD_COLOR[key], zorder=z,
                 marker="o" if key == "raw" else None, ms=2)
    lim = (0, 60)
    ax2.plot(lim, lim, color=METHOD_COLOR["obs"], lw=0.6, ls=":", zorder=0)
    ax2.set_xlim(lim)
    ax2.set_ylim(lim)
    ax2.set_aspect("equal")
    ax2.set_xlabel("Observed quantile (mm)")
    ax2.set_ylabel("Corrected quantile (mm)")
    ax2.text(57, 53, "1:1", fontsize=7, ha="right", va="top", color="#444444")
    ax2.text(0.04, 0.96, "Quantiles 0.90–0.999", transform=ax2.transAxes, fontsize=7,
             va="top", color="#444444")
    panel_label(ax2, "b")

    h, lab = ax1.get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", bbox_to_anchor=(0.5, 1.06), ncol=5,
               columnspacing=1.6)
    save(fig, "fig02_parity")


if __name__ == "__main__":
    main()
