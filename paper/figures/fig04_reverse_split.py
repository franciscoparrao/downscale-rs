#!/usr/bin/env python3
"""Fig. 4 — The reverse split as a data-quality diagnostic.

(a) Residual mean bias of EQM when calibrating on one half of the record and
    validating on the other, in both directions, for two record lengths.
(b) Ratio of observed to ERA5 precipitation totals by period, relative to
    its 1979–2018 mean.

Input: paper/results/reverse_split*.csv and obs_era5_ratio_by_period.csv
(cargo example paper_sensitivity; scripts/diagnose_era5_break.py).
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from style import DOUBLE, GREY, PERIOD_COLOR, RESULTS, VERMILLION, note, panel_label, save, setup_style

EXCLUDE = ["Arica", "Antofagasta"]  # corrected totals collapse with 100 quantiles


def main():
    setup_style()
    full = pd.read_csv(RESULTS / "reverse_split_1950.csv")
    sat = pd.read_csv(RESULTS / "reverse_split.csv")
    ratio = pd.read_csv(RESULTS / "obs_era5_ratio_by_period.csv").set_index("station")
    stations = [s for s in full.drop_duplicates("station").sort_values("lat", ascending=False).station
                if s not in EXCLUDE]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(DOUBLE, DOUBLE * 0.42),
                                   gridspec_kw={"wspace": 0.28, "width_ratios": [1, 1.05]})

    # (a) forward–reverse residual bias as a segment per station and record.
    for i, st in enumerate(stations):
        y0 = len(stations) - 1 - i
        for df, label, dy in [(full, "1950–2018", 0.17), (sat, "1979–2018", -0.17)]:
            d = df[df.station == st].set_index("direction")["bias_eqm_pct"]
            c = PERIOD_COLOR[label]
            ax1.plot([d["directo"], d["inverso"]], [y0 + dy] * 2, color=c, lw=1.6,
                     solid_capstyle="round", zorder=2)
            ax1.plot(d["directo"], y0 + dy, "o", color=c, ms=4.2, zorder=3)
            ax1.plot(d["inverso"], y0 + dy, "o", mfc="white", mec=c, mew=1.0, ms=4.2, zorder=3)
    ax1.axvline(0, color="#555555", lw=0.6)
    ax1.set_yticks(range(len(stations)))
    ax1.set_yticklabels(stations[::-1])
    ax1.tick_params(axis="y", length=0)
    ax1.set_xlim(-34, 42)
    ax1.set_ylim(-0.6, len(stations) - 0.4)
    ax1.set_xlabel("Residual mean bias after EQM (% of observed mean)")
    ax1.plot([], [], "o", color="#444444", ms=4.2, label="Calibrated on first half")
    ax1.plot([], [], "o", mfc="white", mec="#444444", mew=1.0, ms=4.2, label="Calibrated on second half")
    for label, c in PERIOD_COLOR.items():
        ax1.plot([], [], color=c, lw=1.6, label=f"Record {label}")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.45, 1.20), ncol=2, columnspacing=1.2,
               handletextpad=0.5)
    panel_label(ax1, "a", x=-0.30, y=1.24)

    # (b) observed/ERA5 ratio by period, relative to the 1979–2018 mean.
    periods = list(ratio.columns)
    xs = np.arange(len(periods))
    post = [p for p in periods if int(p[:4]) >= 1979]
    for st in stations:
        rel = ratio.loc[st, periods] / ratio.loc[st, post].mean()
        hi = st == "Coyhaique"
        ax2.plot(xs, rel.to_numpy(), "-o", color=VERMILLION if hi else GREY, lw=1.3 if hi else 0.9,
                 ms=3, alpha=1.0 if hi else 0.85, zorder=3 if hi else 2)
    ax2.axvline(2.5, color="#555555", lw=0.6, ls=":")
    ax2.axhline(1.0, color="#555555", lw=0.5)
    ax2.set_xticks(xs)
    ax2.set_xticklabels([p.replace("-", "–\n") for p in periods], fontsize=7)
    ax2.set_ylim(0.7, 1.95)
    ax2.set_ylabel("Observed / ERA5 total\n(relative to 1979–2018)")
    ax2.text(2.58, 1.90, "1979", fontsize=7, va="top", color="#444444")
    note(ax2, "Coyhaique: station\nrecord drops ~1970", xy=(1.05, ratio.loc["Coyhaique", periods[1]]
         / ratio.loc["Coyhaique", post].mean()), xytext=(2.75, 1.66))
    note(ax2, "Other stations: level\nshift at 1979", xy=(2.05, 1.19), xytext=(3.4, 1.36))
    panel_label(ax2, "b", x=-0.24, y=1.24)
    save(fig, "fig04_reverse_split")


if __name__ == "__main__":
    main()
