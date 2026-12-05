#!/usr/bin/env python3
"""Fig. 6 — Bias correction of reanalysis and CMIP6 models at Quinta Normal
(calibration 1979–1999, validation 2000–2018): mean annual precipitation and
wet-day frequency before and after empirical quantile mapping. The HighResMIP
series are the model output without the service's default adjustment.

Input: paper/results/gcm_highres.csv and gcm_raw.csv
(scripts/experiment_gcm.py, scripts/experiment_gcm_raw.py).
"""
import pandas as pd
import matplotlib.pyplot as plt

from style import DOUBLE, METHOD_COLOR, RESULTS, note, panel_label, save, setup_style

LABEL = {
    "ERA5": "ERA5", "MRI_AGCM3_2_S": "MRI-AGCM3-2-S", "EC_Earth3P_HR": "EC-Earth3P-HR",
    "MPI_ESM1_2_XR": "MPI-ESM1-2-XR", "CMCC_CM2_VHR4": "CMCC-CM2-VHR4",
}
GROUPS = [  # (title, rows)
    ("Reanalysis, 0.25°", ["ERA5"]),
    ("HighResMIP, 20–51 km", ["MRI-AGCM3-2-S", "EC-Earth3P-HR", "MPI-ESM1-2-XR",
                              "CMCC-CM2-VHR4"]),
    ("CMIP6, 250–500 km", ["MPI-ESM1-2-LR", "CanESM5", "IPSL-CM6A-LR"]),
]


def main():
    setup_style()
    hi = pd.read_csv(RESULTS / "gcm_highres.csv")
    obs_wet = hi[hi.source == "obs"].wet_pct_raw.iloc[0]
    obs_mm = hi[hi.source == "obs"].mm_year_raw.iloc[0]
    hi = hi[hi.source != "obs"].assign(name=lambda d: d.source.map(LABEL))
    raw = pd.read_csv(RESULTS / "gcm_raw.csv").rename(columns={"model": "name"})
    df = pd.concat([hi, raw]).set_index("name")
    # Corrected mean = observed validation mean + residual mean bias (mm/d).
    df["mm_year_cor"] = obs_mm + df.bias_cor * 365.25

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(DOUBLE, DOUBLE * 0.40), sharey=True,
                                   gridspec_kw={"wspace": 0.08})
    y, ticks, labels = 0.0, [], []
    for title, names in GROUPS:
        ax1.text(-0.025, y + 0.05, title, transform=ax1.get_yaxis_transform(), fontsize=7.5,
                 fontweight="bold", va="center", ha="right", color="#333333")
        y -= 1
        for nme in names:
            r = df.loc[nme]
            for ax, a, b in [(ax1, r.mm_year_raw, r.mm_year_cor),
                             (ax2, r.wet_pct_raw, r.wet_pct_cor)]:
                ax.plot([a, b], [y, y], color="#bbbbbb", lw=1.4, zorder=1, solid_capstyle="round")
                ax.plot(a, y, "o", color=METHOD_COLOR["raw"], ms=4.6, zorder=2)
                ax.plot(b, y, "o", color=METHOD_COLOR["downscale-rs"], ms=4.6, zorder=3)
            ticks.append(y)
            labels.append(nme)
            y -= 1
        y -= 0.45

    ax1.axvline(obs_mm, color=METHOD_COLOR["obs"], lw=0.8, ls="--", zorder=0)
    ax1.text(obs_mm + 15, 0.45, f"Observed, {obs_mm:.0f}", fontsize=7, va="top", color="#222222")
    ax1.set_xlim(0, 1200)
    ax1.set_xlabel("Mean precipitation (mm yr$^{-1}$)")
    ax1.set_yticks(ticks)
    ax1.set_yticklabels(labels, fontsize=7.5)
    ax1.tick_params(axis="y", length=0)
    ax1.set_ylim(y + 0.9, 0.6)
    ax2.tick_params(axis="y", length=0)
    ax2.axvline(obs_wet, color=METHOD_COLOR["obs"], lw=0.8, ls="--", zorder=0)
    ax2.text(obs_wet + 1.2, 0.45, f"Observed, {obs_wet:.0f}%", fontsize=7, va="top", color="#222222")
    ax2.set_xlim(0, 72)
    ax2.set_xlabel("Wet days (≥ 0.1 mm), % of days")

    ipsl = df.loc["IPSL-CM6A-LR"]
    note(ax2, f"IPSL: rain on {ipsl.wet_pct_raw:.0f}% of days;\nKS {ipsl.ks_raw:.2f} → {ipsl.ks_cor:.3f}",
         xy=(ipsl.wet_pct_raw - 0.8, ticks[-1] + 0.18), xytext=(36, ticks[-3] + 0.1))
    mpi = df.loc["MPI-ESM1-2-XR"]
    note(ax1, f"raw KS only {mpi.ks_raw:.3f}", xy=(mpi.mm_year_raw - 20, ticks[3]),
         xytext=(700, ticks[3] + 0.9), ha="left")
    panel_label(ax1, "a", x=-0.52, y=1.12)
    panel_label(ax2, "b", x=-0.04, y=1.12)
    h = [plt.Line2D([], [], marker="o", ls="", color=METHOD_COLOR["raw"], ms=4.6, label="Raw model"),
         plt.Line2D([], [], marker="o", ls="", color=METHOD_COLOR["downscale-rs"], ms=4.6,
                    label="Corrected (EQM)")]
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.56, 1.04), ncol=2,
               columnspacing=1.8, handletextpad=0.4)
    save(fig, "fig06_gcm")


if __name__ == "__main__":
    main()
