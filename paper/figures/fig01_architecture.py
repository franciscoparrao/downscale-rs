#!/usr/bin/env python3
"""Fig. 1 — Architecture of downscale-rs: a dependency-free Rust core, four
interfaces, inputs, the downstream hydrological models and the verification
layer.

The figure is a diagram, not a data plot, so it is written as SVG (editable
in Inkscape) and converted to PDF and a PNG preview with PyMuPDF. Units are
millimetres; the canvas is the Elsevier double-column width (190 mm).
"""
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent / "out"
W, H = 190, 97

# Wong (2011) palette, as in style.py, with light fills for the boxes.
BLUE, ORANGE, GREEN, GREY = "#0072B2", "#E69F00", "#009E73", "#8C8C8C"
FILL = {"core": "#EAF3FA", "tile": "#FFFFFF", "io": "#F3F3F3", "api": "#FDF3E1",
        "down": "#E5F4EE", "ver": "#F7F7F7"}
INK = "#222222"
FONT = "Helvetica, Arial, sans-serif"

parts = []


def rect(x, y, w, h, fill, stroke, dash=None, rx=1.2, sw=0.35):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')


def text(x, y, s, size=2.05, weight="normal", anchor="middle", color=INK, style="normal"):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    parts.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
                 f'font-weight="{weight}" font-style="{style}" text-anchor="{anchor}" '
                 f'fill="{color}">{s}</text>')


def lines(x, y, rows, size=2.05, lead=2.75, **kw):
    for i, r in enumerate(rows):
        text(x, y + i * lead, r, size=size, **kw)


def line(x1, y1, x2, y2, color=GREY, sw=0.35):
    parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                 f'stroke-width="{sw}"/>')


def arrow(x1, y1, x2, y2, color=GREY, sw=0.35, head=1.4):
    """Straight arrow; the head is a filled triangle (no SVG markers)."""
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - head * math.cos(a), y2 - head * math.sin(a)
    line(x1, y1, bx, by, color, sw)
    px, py = -math.sin(a) * head * 0.45, math.cos(a) * head * 0.45
    parts.append(f'<polygon points="{x2},{y2} {bx + px},{by + py} {bx - px},{by - py}" '
                 f'fill="{color}"/>')


def box(x, y, w, h, title, body, kind, stroke, tsize=2.3, bsize=2.0):
    rect(x, y, w, h, FILL[kind], stroke)
    n = 1 + len(body)
    top = y + h / 2 - (n - 1) * 1.35 + 0.75
    text(x + w / 2, top, title, size=tsize, weight="bold")
    lines(x + w / 2, top + 2.8, body, size=bsize, lead=2.6, color="#333333")


def build():
    # Inputs
    text(17, 10, "Inputs", size=2.3, weight="bold", color="#555555")
    box(2, 16, 30, 22, "Station data", ["daily series", "(CSV)"], "io", GREY)
    box(2, 44, 30, 26, "Model output", ["reanalysis, GCM, RCM", "series or", "[time, lat, lon] fields"],
        "io", GREY)
    arrow(32, 27, 40, 27)
    arrow(32, 57, 40, 57)

    # Core
    rect(40, 5, 86, 74, FILL["core"], BLUE, sw=0.5)
    text(83, 10.8, "downscale-core", size=2.9, weight="bold", color=BLUE)
    text(83, 14.9, "Rust · no I/O · one dependency (thiserror) · deterministic", size=2.0,
         color="#333333")
    tiles = [
        ("Univariate bias correction", ["EQM · parametric QM", "QDM (also by windows)",
                                        "delta change · wet-day threshold"]),
        ("Multivariate", ["Schaake shuffle", "MBCn, two- and three-sample"]),
        ("Statistical downscaling", ["analogues (exact k-d tree)", "linear regression"]),
        ("Gridded fields", ["cell-by-cell correction", "with missing-data mask"]),
        ("Validation", ["temporal split", "RMSE · KS · quantile bias"]),
        ("Forcing interface", ["contiguous daily axis", "areal average · Hargreaves PET"]),
    ]
    for k, (title, body) in enumerate(tiles):
        col, row = k % 2, k // 2
        box(43 + col * 41, 19 + row * 19.5, 39, 17, title, body, "tile", "#9CC3E0",
            tsize=2.2, bsize=1.95)

    # Interfaces
    text(149, 10, "Interfaces", size=2.3, weight="bold", color="#555555")
    apis = [("Rust library", ["crate downscale-core"]),
            ("CLI: downscale", ["CSV in, CSV out"]),
            ("Python: downscale_rs", ["PyO3, NumPy arrays;", "NetCDF via xarray"]),
            ("WebAssembly", ["in-browser demo"])]
    ys = [14, 31, 48, 65]
    for (title, body), y in zip(apis, ys):
        box(134, y, 30, 14, title, body, "api", ORANGE, tsize=2.15, bsize=1.95)
    line(126, 42, 130, 42)
    line(130, 21, 130, 72)
    for y in ys:
        arrow(130, y + 7, 134, y + 7)

    # Downstream hydrological models
    text(179, 30, "Impact", size=2.3, weight="bold", color="#555555")
    text(179, 33, "models", size=2.3, weight="bold", color="#555555")
    box(170, 37, 18, 17, "rainflow", ["GR4J, HBV"], "down", GREEN, tsize=2.2, bsize=1.95)
    line(164, 38, 167, 38)
    line(164, 55, 167, 55)
    line(167, 38, 167, 55)
    arrow(167, 45.5, 170, 45.5)
    lines(179, 58, ["forcing CSV", "date, pr, pet,", "tmean"], size=1.85, lead=2.4,
          color="#444444", style="italic")

    # Verification layer
    rect(40, 83, 124, 12, FILL["ver"], "#AAAAAA", dash="1.2,0.8")
    text(102, 87.6, "Verification: unit, integration and property tests; continuous integration "
         "(fmt, clippy, tests, Python, WASM)", size=1.95)
    text(102, 91.4, "Numerical parity with xsdba (EQM, QDM, MBCn), a NumPy replica of EQM and "
         "SciPy (parametric QM)", size=1.95)


def main():
    build()
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" '
           f'viewBox="0 0 {W} {H}">\n<rect width="{W}" height="{H}" fill="white"/>\n'
           + "\n".join(parts) + "\n</svg>\n")
    OUT.mkdir(exist_ok=True)
    src = OUT / "fig01_architecture.svg"
    src.write_text(svg)
    doc = pymupdf.open(src)
    pdf = pymupdf.open("pdf", doc.convert_to_pdf())
    pdf.save(OUT / "fig01_architecture.pdf")
    pdf[0].get_pixmap(dpi=300).save(OUT / "fig01_architecture_preview.png")
    print(f"written {OUT / 'fig01_architecture'}.pdf (and .svg)")


if __name__ == "__main__":
    main()
