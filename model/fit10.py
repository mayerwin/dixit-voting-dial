"""Measure the original glyphs (deboss between z=2.45 and 2.8 on the number disc) and the top shell window."""
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely import affinity
from sections import section

disc = trimesh.load("../original/stl/shapr3d_export_2025-06-22_16h52m_id2.stl")
c = (disc.bounds[0] + disc.bounds[1]) / 2
disc.apply_translation([-c[0], -c[1], 0])
g = section(disc, 2.45).difference(section(disc, 2.8))
glyphs = [p for p in g.geoms if p.area > 5]
glyphs = sorted(glyphs, key=lambda p: (np.degrees(np.arctan2(p.centroid.x, p.centroid.y)) + 360) % 360)
print("glyphs:", len(glyphs))
for i, p in enumerate(glyphs):
    a = np.arctan2(p.centroid.x, p.centroid.y)
    r = np.hypot(p.centroid.x, p.centroid.y)
    up = affinity.rotate(p, np.degrees(a), origin=(0, 0))
    b = up.bounds
    radii = [np.hypot(x, y) for x, y in p.exterior.coords]
    print(f" {i+1}: angle {np.degrees(a):6.1f} r_centroid {r:5.2f} width {b[2]-b[0]:5.2f} "
          f"height {b[3]-b[1]:5.2f} r {min(radii):5.2f}-{max(radii):5.2f} area {p.area:5.1f}")
gaps = [glyphs[i].distance(glyphs[(i + 1) % len(glyphs)]) for i in range(len(glyphs))]
print("neighbour gaps", np.round(gaps, 2), "min", round(min(gaps), 2))
import pickle
pickle.dump(glyphs, open("glyphs_orig.pkl", "wb"))

shell = trimesh.load("../original/stl/dixit_id16.stl")
c2 = (shell.bounds[0] + shell.bounds[1]) / 2
shell.apply_translation([-c2[0], -c2[1], 0])
print("shell centre offset used", np.round(c2[:2], 2))
s0 = section(shell, 0.1)
qs = [s0] if s0.geom_type == "Polygon" else list(s0.geoms)
for q in qs:
    print("shell outer bounds", np.round(q.bounds, 2))
    for h in q.interiors:
        h = Polygon(h)
        print(" hole centroid", np.round([h.centroid.x, h.centroid.y], 2), "area", round(h.area, 1),
              "eq diam", round(2 * np.sqrt(h.area / np.pi), 2), "bounds", np.round(h.bounds, 2))
