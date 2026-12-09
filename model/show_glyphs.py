"""Render the original 7 glyphs upright, side by side, to identify the font."""
import pickle, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import affinity

G = [p for p in pickle.load(open("glyphs_orig.pkl", "rb")) if p.area > 20]
G = sorted(G, key=lambda p: ((np.degrees(np.arctan2(p.centroid.x, p.centroid.y)) + 30) % 360))
fig, axs = plt.subplots(1, 7, figsize=(14, 3))
for ax, p in zip(axs, G):
    a = np.degrees(np.arctan2(p.centroid.x, p.centroid.y))
    q = affinity.rotate(p, a, origin=(0, 0))
    for poly in getattr(q, "geoms", [q]):
        x, y = poly.exterior.xy
        ax.fill(x, y, color="k")
        for i in poly.interiors:
            x, y = i.xy
            ax.fill(x, y, color="w")
    ax.set_aspect("equal"); ax.axis("off")
fig.savefig("glyphs_orig.png", dpi=100, bbox_inches="tight")
