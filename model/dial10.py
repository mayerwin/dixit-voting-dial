"""Dixit voting dial, 10 numbers, original size and style (remix of MartijnR's dial, CC BY-NC-SA).

Changes from the original (everything else is the original mesh):
  number disc: 10 digits (original 1-7, derived 8/9/0, see digits.py) at 36 deg pitch,
               digit scale K, bbox-centred at R_NUM; 10 detent dimples (the original dimple
               geometry, copied) at DIMPLE_R; same 0.2 mm deboss, + a separate inlay part.
  cap:         window D WIN_D at R_NUM (was D 20.1 at 22.24); the two detent bumps (original
               geometry, copied) moved to DIMPLE_R at +-72 deg (3 pitches from the window).
  base:        unchanged.
Run: py -3 dial10.py  -> out/*.stl and a report.
"""
import os, numpy as np, trimesh
import manifold3d as mf
from shapely.geometry import Polygon
from shapely import affinity
import digits, layout10

E = os.environ.get
K = float(E("K", 0.59))            # digit scale (14.2 mm -> 8.4 mm)
TEN_GAP = float(E("TEN_GAP", 0.6)) # 1-to-0 gap inside "10" at full scale (mm)
TEN_SX = float(E("TEN_SX", 1.0))   # "10" width factor
TEN_S = float(E("TEN_S", 1.0))     # "10" size factor vs the single digits
R_NUM = float(E("R_NUM", 24.8))    # radius of digit bbox centres = window centre radius
# Final (option E): K=0.715 R_NUM=24.6 TEN_GAP=0 TEN_SX=0.92 TEN_S=0.9. Its digit tops reach 0.8 mm past the
# finger cutout's edge (r 29.0); make_size.py narrows the cutout instead of shrinking the digits (2026-11-22).
M_IN = 1.0          # window inner margin around the widest number
DIMPLE_R = 11.0
PITCH = 36.0
OUT = E("OUT", "out")
os.makedirs(OUT, exist_ok=True)


def to_mf(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                               tri_verts=np.asarray(m.faces, np.uint32)))


def to_tm(M):
    me = M.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def cs_from(geom):
    rings = []
    for p in getattr(geom, "geoms", [geom]):
        if p.is_empty:
            continue
        p = p.buffer(0)
        for q in getattr(p, "geoms", [p]):
            rings.append(np.asarray(q.exterior.coords)[:-1])
            rings += [np.asarray(i.coords)[:-1] for i in q.interiors]
    return mf.CrossSection(rings, mf.FillRule.EvenOdd)


def prism(geom, z0, z1):
    return mf.Manifold.extrude(cs_from(geom), z1 - z0).translate((0, 0, z0))


def cyl(x, y, r, z0, z1, n=96):
    return mf.Manifold.cylinder(z1 - z0, r, r, n).translate((x, y, z0))


def load_centered(name):
    m = trimesh.load(f"../original/stl/{name}.stl")
    c = (m.bounds[0] + m.bounds[1]) / 2
    m.apply_translation([-c[0], -c[1], -m.bounds[0][2]])
    return m


def report(name, M):
    t = to_tm(M)
    parts = [p for p in t.split(only_watertight=False) if abs(p.volume) > 0.01]   # drop zero-volume slivers
    t = trimesh.util.concatenate(parts)
    print(f"{name}: vol {M.volume():.1f} mm3, bbox {np.round(t.bounds, 2).tolist()}, watertight {t.is_watertight}, "
          f"genus {M.genus()}, tris {M.num_tri()}")
    t.export(os.path.join(OUT, f"{name}.stl"))
    return t


# ---------------------------------------------------------------- digits
digits_ten = digits.ten
g = digits.build()
gl = [g[c] for c in "123456789"] + [layout10.make_ten(g, TEN_GAP, TEN_SX, TEN_S)]
gl = [affinity.scale(q, K, K, origin=(0, 0)) for q in gl]
placed = layout10.place(gl, R_NUM)          # number i at -(36 i) deg, i.e. clockwise from +y like the original
need = max(np.max(np.hypot(*(np.array([c for p in getattr(q, "geoms", [q]) for c in p.exterior.coords]) - [0, 0]).T))
           for q in [affinity.translate(x, 0, 0) for x in gl])
WIN_D = round(2 * (need + M_IN), 1)
print(f"digits: height {14.2*K:.1f} mm, '10' width {gl[9].bounds[2]-gl[9].bounds[0]:.1f}, window D {WIN_D}")

# ---------------------------------------------------------------- number disc
disc0 = load_centered("shapr3d_export_2025-06-22_16h52m_id2")
D0 = to_mf(disc0)
TOP = 2.9
body = mf.Manifold.extrude(D0.slice(1.0), TOP)          # plain slab: scalloped outline + centre hole
# original dimple void (first dimple), recentred on its own axis
th = np.radians(41.7)
ang = []
from sections import cs_to_shapely
s = cs_to_shapely(D0.slice(2.85))
holes = [Polygon(h) for p in getattr(s, "geoms", [s]) for h in p.interiors]
dimples = [h for h in holes if 8 < np.hypot(h.centroid.x, h.centroid.y) < 10.5]
assert len(dimples) == 7, len(dimples)
d0 = dimples[0].centroid
void = cyl(d0.x, d0.y, 2.75, 1.8, TOP + 0.5) - D0
void = void.translate((-d0.x, -d0.y, 0))
print(f"dimple: r {np.hypot(d0.x, d0.y):.2f}, void vol {void.volume():.2f}")
num_angles = [-(PITCH * i) for i in range(10)]      # shapely-rotate angles (ccw +) of each number
for a in num_angles:
    rad = np.radians(90 + a)                         # number i sits at polar angle 90+a
    body = body - void.translate((DIMPLE_R * np.cos(rad), DIMPLE_R * np.sin(rad), 0))
deb = mf.Manifold.batch_boolean([prism(q, TOP - 0.2, TOP + 0.5) for q in placed], mf.OpType.Add)
body = body - deb
inlay = mf.Manifold.batch_boolean([prism(q, TOP - 0.2, TOP) for q in placed], mf.OpType.Add)
report("disc10_body", body)
report("disc10_numbers", inlay)

# ---------------------------------------------------------------- cap
cap0 = load_centered("dixit_id16")
R_OUT = (cap0.bounds[1][1] - cap0.bounds[0][1]) / 2
ax = cap0.bounds[0][0] + R_OUT
cap0.apply_translation([-ax, 0, 0])                 # axis at the origin
C0 = to_mf(cap0)
PLATE = 1.68
s0 = cs_to_shapely(C0.slice(0.1))
wins = [Polygon(h) for p in getattr(s0, "geoms", [s0]) for h in p.interiors]
win = max(wins, key=lambda p: p.area)
wc = win.centroid
print(f"cap: axis offset {ax:.2f}, old window centre ({wc.x:.2f},{wc.y:.2f}) D {2*np.sqrt(win.area/np.pi):.2f}")
for z in (0.5, 1.0, 1.6):
    sz = cs_to_shapely(C0.slice(z))
    w2 = max([Polygon(h) for p in getattr(sz, "geoms", [sz]) for h in p.interiors], key=lambda p: p.area)
    print(f"  window D at z {z}: {2*np.sqrt(w2.area/np.pi):.2f}")
cap = C0 + cyl(wc.x, wc.y, np.sqrt(win.area / np.pi) + 0.3, 0, PLATE)          # fill old window
wdir = np.arctan2(wc.y, wc.x)                                                 # window direction (180 deg)
cap = cap - cyl(R_NUM * np.cos(wdir), R_NUM * np.sin(wdir), WIN_D / 2, -1, PLATE + 1, 192)
# bumps: find them above the plate, copy, remove, re-add at the new places
sb = cs_to_shapely(C0.slice(2.0))
bumps = [p for p in getattr(sb, "geoms", [sb]) if p.area < 40]
assert len(bumps) == 2, len(bumps)
new_cap = cap
for i, b in enumerate(bumps):
    c = b.centroid
    piece = C0 ^ cyl(c.x, c.y, 2.9, PLATE - 0.3, 4.0)
    new_cap = new_cap - cyl(c.x, c.y, 2.9, PLATE, 4.0) + cyl(c.x, c.y, 2.9, PLATE - 0.3, PLATE)
    print(f"  old bump {i}: ({c.x:.2f},{c.y:.2f}) r {np.hypot(c.x, c.y):.2f} angle {np.degrees(np.arctan2(c.y, c.x)):.1f}")
    if i == 0:
        bump = piece.translate((-c.x, -c.y, 0))
for sgn in (1, -1):
    a = wdir + sgn * np.radians(3 * PITCH)
    new_cap = new_cap + bump.translate((DIMPLE_R * np.cos(a), DIMPLE_R * np.sin(a), 0))
    print(f"  new bump at angle {np.degrees(a):.1f}, r {DIMPLE_R}")
report("cap10", new_cap)

# ---------------------------------------------------------------- base (unchanged, recentred on the axis)
base0 = load_centered("dixit_id18")
report("base", to_mf(base0))
np.save(os.path.join(OUT, "params.npy"), dict(K=K, R_NUM=R_NUM, WIN_D=WIN_D, DIMPLE_R=DIMPLE_R, cap_axis=ax))
import json
json.dump(dict(K=K, R_NUM=R_NUM, TEN_GAP=TEN_GAP, TEN_SX=TEN_SX, TEN_S=TEN_S, win_d=WIN_D,
               digit_h=round(14.2 * K, 2), ten_h=round(gl[9].bounds[3] - gl[9].bounds[1], 2)),
          open(os.path.join(OUT, "params.json"), "w"), indent=1)
