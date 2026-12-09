"""Sheet: original digits (top row) vs candidate fonts' 1-9,0.  python font_compare.py out.png font1 font2 ..."""
import sys, os, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import affinity
from font_match import ref_glyphs, text_geom


def draw(ax, g):
    for poly in getattr(g, "geoms", [g]):
        if poly.is_empty:
            continue
        x, y = poly.exterior.xy
        ax.fill(x, y, color="k")
        for i in poly.interiors:
            x, y = i.xy
            ax.fill(x, y, color="w")
    ax.set_aspect("equal"); ax.axis("off")


fonts = sys.argv[2:]
fig, axs = plt.subplots(len(fonts) + 1, 10, figsize=(12, 1.3 * (len(fonts) + 1)))
for k, g in enumerate(ref_glyphs()):
    draw(axs[0][k], g)
axs[0][0].set_title("original", fontsize=7, loc="left")
for r, f in enumerate(fonts, 1):
    for k, ch in enumerate("1234567890"):
        draw(axs[r][k], text_geom(ch, f))
    axs[r][0].set_title(os.path.basename(f), fontsize=7, loc="left")
for k in range(7, 10):
    axs[0][k].axis("off")
fig.savefig(sys.argv[1], dpi=80, bbox_inches="tight")
