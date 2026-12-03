#!/usr/bin/env python3
"""Fig. 3 — Daily correlation between station precipitation and ERA5 as a
function of the UTC hour at which the 24-h accumulation window starts.

Input: paper/results/window_sweep.csv (scripts/era5_window.py --sweep).
"""
import cmocean
import pandas as pd
import matplotlib.pyplot as plt

from style import RESULTS, SINGLE, save, setup_style


def main():
    setup_style()
    df = pd.read_csv(RESULTS / "window_sweep.csv")
    df = df[df.station != "Arica"]  # almost no rain: the correlation is not informative
    stations = df.drop_duplicates("station").sort_values("lat", ascending=False)
    cmap = cmocean.cm.haline
    fig, ax = plt.subplots(figsize=(SINGLE, SINGLE * 0.86))

    ax.axvline(12, color="#999999", lw=0.6, ls=":")
    ends = []
    for i, (_, st) in enumerate(stations.iterrows()):
        d = df[df.station == st.station].sort_values("start_hour_utc")
        c = cmap(0.05 + 0.68 * i / (len(stations) - 1))
        ax.plot(d.start_hour_utc, d["corr"], color=c, lw=1.2)
        best = d.loc[d["corr"].idxmax()]
        ax.plot(best.start_hour_utc, best["corr"], "o", color=c, ms=3.2, mec="white", mew=0.4,
                zorder=3)
        ends.append([d["corr"].iloc[-1], st.station, c])

    # Direct labels on the right, nudged apart where curves end close together.
    ends.sort()
    for k in range(1, len(ends)):
        ends[k][0] = max(ends[k][0], ends[k - 1][0] + 0.036)
    for y, name, c in ends:
        ax.text(24.5, y, name, color=c, fontsize=7, va="center")

    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 4))
    ax.set_ylim(0.2, 0.82)
    ax.set_xlabel("Start of the 24-h window (hour, UTC)")
    ax.set_ylabel("Daily correlation, station vs ERA5")
    ax.text(0.7, 0.812, "API daily aggregate", fontsize=7, va="top", color="#444444")
    ax.text(12.4, 0.812, "Station day (12–12 UTC)", fontsize=7, va="top", color="#444444")
    s = df[df.station == "Santiago"].set_index("start_hour_utc")["corr"]
    ax.text(23.5, 0.215, f"Santiago: {s[0]:.2f} at 0 h, {s[12]:.2f} at 12 h", fontsize=7,
            ha="right", va="bottom", color="#222222")
    save(fig, "fig03_window")


if __name__ == "__main__":
    main()
