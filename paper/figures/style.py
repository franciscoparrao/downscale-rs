"""Shared style for the figures of the downscale-rs paper (Elsevier, EMS).

Adapted from the author's publication style template: colour-blind-safe
palette (Wong 2011), bottom-left spines, inward ticks, exact column widths.
Text uses Liberation Sans (metric-compatible with Arial) from `fonts/` when
present, so the figures do not depend on the fonts installed on the machine.
"""
from pathlib import Path

import matplotlib as mpl
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RESULTS = ROOT / "paper" / "results"
OUT = HERE / "out"

# Elsevier column widths (mm → in).
SINGLE, ONE_HALF, DOUBLE = 90 / 25.4, 140 / 25.4, 190 / 25.4

# Wong (2011) colour-blind-safe palette.
BLACK, ORANGE, SKY, GREEN, YELLOW, BLUE, VERMILLION, PURPLE = (
    "#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7")
GREY = "#8C8C8C"

# One colour per entity, reused across every figure.
METHOD_COLOR = {
    "obs": BLACK,
    "raw": GREY,
    "downscale-rs": BLUE,
    "xsdba": ORANGE,
    "cmethods": VERMILLION,
}
PERIOD_COLOR = {"1950–2018": VERMILLION, "1979–2018": BLUE}

# Station names as stored in the result tables → labels used in the paper.
STATION_LABEL = {"Concepción": "Concepción"}  # names are already in final form


def setup_style():
    mpl.rcdefaults()
    for f in sorted((HERE / "fonts").glob("*.ttf")):
        fm.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"],
        "mathtext.fontset": "custom",
        "mathtext.rm": "Liberation Sans",
        "mathtext.it": "Liberation Sans:italic",
        "mathtext.bf": "Liberation Sans:bold",
        "font.size": 8,
        "axes.labelsize": 8.5,
        "axes.titlesize": 9,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#333333",
        "axes.labelcolor": "#222222",
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "xtick.minor.size": 1.5,
        "ytick.minor.size": 1.5,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.minor.width": 0.4,
        "ytick.minor.width": 0.4,
        "xtick.color": "#333333",
        "ytick.color": "#333333",
        "grid.alpha": 0.3,
        "grid.linewidth": 0.4,
        "grid.color": "#bbbbbb",
        "lines.linewidth": 1.2,
        "lines.markersize": 4,
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42,  # embed TrueType: text stays editable
        "ps.fonttype": 42,
    })


def panel_label(ax, label, x=-0.17, y=1.12):
    ax.text(x, y, f"({label})", transform=ax.transAxes, fontsize=9.5, fontweight="bold",
            va="top", ha="left")


def note(ax, text, xy, xytext, ha="left", va="center", **kw):
    """Annotation with a thin arrow pointing at a feature of the data."""
    props = dict(arrowstyle="->", color="#333333", lw=0.6, shrinkA=2, shrinkB=2)
    props.update(kw.pop("arrowprops", {}))
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=7, ha=ha, va=va, color="#222222",
                arrowprops=props, **kw)


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}_preview.png", dpi=300)
    plt.close(fig)
    print(f"written {OUT / name}.pdf")
