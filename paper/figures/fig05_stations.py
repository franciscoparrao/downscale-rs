#!/usr/bin/env python3
"""Fig. 5 — Bias correction along Chile's climate gradient (nine stations,
1979–2018, validation period): distribution distance and wet-day frequency
before and after empirical quantile mapping.

Input: paper/results/multistation.csv (scripts/experiment_multistation.py).
"""
import pandas as pd
import matplotlib.pyplot as plt

from style import DOUBLE, METHOD_COLOR, RESULTS, note, panel_label, save, setup_style

REGIME = {
    "desierto extremo": "hyper-arid", "desierto costero": "coastal desert",
    "semiárido": "semi-arid", "mediterráneo": "Mediterranean",
    "medit. húmedo": "humid Mediterranean", "templado lluvioso": "temperate rainy",
    "oceánico lluvioso": "oceanic rainy", "patagónico": "Patagonian",
    "subpolar estepario": "subpolar steppe",
}


def dumbbell(ax, y, raw, cor):
    ax.plot([raw, cor], [y, y], color="#bbbbbb", lw=1.4, zorder=1, solid_capstyle="round")
    ax.plot(raw, y, "o", color=METHOD_COLOR["raw"], ms=4.6, zorder=2)
    ax.plot(cor, y, "o", color=METHOD_COLOR["downscale-rs"], ms=4.6, zorder=3)


def main():
    setup_style()
    df = pd.read_csv(RESULTS / "multistation.csv").sort_values("lat", ascending=False)
    n = len(df)
    ys = list(range(n - 1, -1, -1))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(DOUBLE, DOUBLE * 0.42), sharey=True,
                                   gridspec_kw={"wspace": 0.08})

    for y, (_, r) in zip(ys, df.iterrows()):
        dumbbell(ax1, y, r.ks_raw, r.ks_cor)
        dumbbell(ax2, y, r.wet_pct_raw, r.wet_pct_cor)
        ax2.plot(r.wet_pct_obs, y, "|", color=METHOD_COLOR["obs"], ms=9, mew=1.3, zorder=4)

    ax1.set_xscale("log")
    ax1.set_xlim(0.002, 1.0)
    ax1.set_xlabel("Kolmogorov–Smirnov distance to observations")
    ax1.set_yticks(ys)
    ax1.set_yticklabels([f"{r.station}\n{REGIME[r.regime]}, {r.obs_mm_year:.0f} mm yr$^{{-1}}$"
                         for _, r in df.iterrows()], fontsize=7, linespacing=1.05)
    ax1.tick_params(axis="y", length=0)
    ax1.set_ylim(-0.6, n - 0.4)
    ax2.tick_params(axis="y", length=0)
    ax2.set_xlim(-2, 74)
    ax2.set_xlabel("Wet days (≥ 0.1 mm), % of days")

    arica = df[df.station == "Arica"].iloc[0]
    note(ax2, "Arica: corrected series has no\nwet days (100 quantiles), yet KS = "
         f"{arica.ks_cor:.3f}", xy=(arica.wet_pct_cor + 1.0, ys[0] - 0.15), xytext=(24, ys[0] - 1.5))
    panel_label(ax1, "a", x=-0.52, y=1.10)
    panel_label(ax2, "b", x=-0.04, y=1.10)

    h = [plt.Line2D([], [], marker="o", ls="", color=METHOD_COLOR["raw"], ms=4.6, label="Raw ERA5"),
         plt.Line2D([], [], marker="o", ls="", color=METHOD_COLOR["downscale-rs"], ms=4.6,
                    label="Corrected (EQM)"),
         plt.Line2D([], [], marker="|", ls="", color=METHOD_COLOR["obs"], ms=9, mew=1.3,
                    label="Observed")]
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.60, 1.03), ncol=3,
               columnspacing=1.8, handletextpad=0.4)
    save(fig, "fig05_stations")


if __name__ == "__main__":
    main()
