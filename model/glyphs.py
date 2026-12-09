"""Measure the number glyphs of a dial disc STL: python glyphs.py <disc.stl> [z_low z_high]"""
import sys, numpy as np, trimesh
from shapely import affinity
from sections import section

m = trimesh.load(sys.argv[1])
c = (m.bounds[0] + m.bounds[1]) / 2
m.apply_translation([-c[0], -c[1], -m.bounds[0][2]])
print("bounds", np.round(m.bounds, 2).tolist())
n = m.face_normals
up = n[:, 2] > 0.99
lv = {}
for z, ar in zip(np.round(m.triangles_center[up][:, 2], 2), m.area_faces[up]):
    lv[z] = lv.get(z, 0) + ar
print("up-facing levels", {k: round(v, 1) for k, v in sorted(lv.items()) if v > 1})
zl, zh = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (m.bounds[1][2] - 0.45, m.bounds[1][2] - 0.1)
g = section(m, zl).difference(section(m, zh))
gs = [p for p in getattr(g, "geoms", [g]) if p.area > 1]
gs = sorted(gs, key=lambda p: (np.degrees(np.arctan2(p.centroid.x, p.centroid.y)) + 360) % 360)
hs = []
for p in gs:
    a = np.degrees(np.arctan2(p.centroid.x, p.centroid.y))
    b = affinity.rotate(p, a, origin=(0, 0)).bounds
    r = np.hypot(p.centroid.x, p.centroid.y)
    print(f" angle {a:7.1f} r {r:5.2f} w {b[2]-b[0]:5.2f} h {b[3]-b[1]:5.2f} area {p.area:5.1f} radial {b[1]:5.2f}-{b[3]:5.2f}")
    if r > 13:
        hs.append(b[3] - b[1])
print("number shapes (r>13):", len(hs), "height median", round(float(np.median(hs)), 2) if hs else None)
