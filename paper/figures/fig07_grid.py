#!/usr/bin/env python3
"""Fig. 7 — Cell-by-cell correction of a gridded field: mean annual
precipitation of a raw CMIP6 model (MPI-ESM1-2-LR, ~200 km) over central and
southern Chile, the ERA5 reference at the cell centres, and the corrected
field (1980–2014).

Input: paper/results/grid_case.npz (scripts/experiment_grid.py).
"""
import cmocean
import numpy as np
import matplotlib.pyplot as plt

from style import ONE_HALF, RESULTS, panel_label, save, setup_style


def main():
    setup_style()
    d = np.load(RESULTS / "grid_case.npz")
    lats, lons = d["lats"], d["lons"]
    fields = [("Raw model", d["gcm"]), ("ERA5 reference", d["era5"]), ("Corrected", d["corrected"])]
    vmax = 100 * np.ceil(max(np.nanmax(f) for _, f in fields) / 100)
    dlat, dlon = np.diff(lats).mean(), np.diff(lons).mean()
    extent = [lons[0] - dlon / 2, lons[-1] + dlon / 2, lats[0] - dlat / 2, lats[-1] + dlat / 2]

    fig, axes = plt.subplots(1, 3, figsize=(ONE_HALF, ONE_HALF * 0.80), sharey=True,
                             gridspec_kw={"wspace": 0.10})
    for ax, (title, f), lab in zip(axes, fields, "abc"):
        im = ax.imshow(f, origin="lower", extent=extent, aspect="auto", cmap=cmocean.cm.rain,
                       vmin=0, vmax=vmax)
        for i, la in enumerate(lats):
            for j, lo in enumerate(lons):
                v = f[i, j]
                if np.isfinite(v):
                    ax.text(lo, la, f"{v:.0f}", ha="center", va="center", fontsize=7,
                            color="white" if v > 0.55 * vmax else "#222222")
        ax.set_xticks(lons)
        ax.set_xticklabels([f"{abs(v):.1f}°W" for v in lons])
        ax.tick_params(length=2)
        ax.text(0.5, 1.025, title, transform=ax.transAxes, ha="center", va="bottom", fontsize=8)
        panel_label(ax, lab, x=-0.06, y=1.10)
        for sp in ax.spines.values():
            sp.set_visible(True)
    axes[0].set_yticks(lats)
    axes[0].set_yticklabels([f"{abs(v):.1f}°S" for v in lats])
    cb = fig.colorbar(im, ax=axes, shrink=0.75, pad=0.03, aspect=22)
    cb.set_label("Mean precipitation (mm yr$^{-1}$)")
    cb.outline.set_linewidth(0.5)
    save(fig, "fig07_grid")


if __name__ == "__main__":
    main()
