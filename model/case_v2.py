"""Case v2 (cap + base), from out/cap10.stl and out/base.stl. The disc is unchanged.

  * Dixit logo: the 0.5 mm deboss on the cap's bed face becomes a flush 2-layer inlay
    (0-0.4 mm) in its own filament; the body closes the last 0.1 mm. Logo slivers are thickened
    by LOGO_GROW per side and specks under 0.05 mm2 dropped, so the first layer has no loose islands.
  * Turning friction: the disc now rests only on a ring under the bumps (floor relieved FLOOR_RELIEF elsewhere);
    bumps unchanged (BUMP_DROP=0), and the base pin goes from D 6.72 to PIN_D
    (disc hole is D 6.87; prints smaller).
Stack-up measured in assembly (profile.py, cap seated at Zc 6.76 by the snap): cap inner face
~5.08 (flat), floor 1.68, disc 2.9: 0.5 mm vertical play; bump tip 4.18 vs disc top 4.58:
0.40 mm squeeze between clicks (original design, same at r 9.09).
"""
import os, numpy as np, trimesh
import manifold3d as mf
from shapely.geometry import Polygon
from shapely.ops import unary_union
from sections import to_manifold, cs_to_shapely


def to_tm(M):
    me = M.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def cs_from(geom):
    rings = []
    for p in getattr(geom, "geoms", [geom]):
        for q in getattr(p.buffer(0), "geoms", [p.buffer(0)]):
            rings.append(np.asarray(q.exterior.coords)[:-1])
            rings += [np.asarray(i.coords)[:-1] for i in q.interiors]
    return mf.CrossSection(rings, mf.FillRule.EvenOdd)


def prism(geom, z0, z1):
    return mf.Manifold.extrude(cs_from(geom), z1 - z0).translate((0, 0, z0))


def cyl(x, y, r, z0, z1, n=96):
    return mf.Manifold.cylinder(z1 - z0, r, r, n).translate((x, y, z0))

BUMP_DROP = float(os.environ.get("BUMP_DROP", 0.0))   # 2026-11-16: bumps kept (the click is fine)
FLOOR_RELIEF = float(os.environ.get("FLOOR_RELIEF", 0.2))
RING = (9.5, 12.5)   # bearing ring radii under the bumps (dimples/bumps at r 11)
PIN_D = float(os.environ.get("PIN_D", 6.5))
LOGO_GROW = 0.05
INLAY = float(os.environ.get("INLAY", 0.8))   # 4 layers at 0.20 (0.4 = 2 layers let the black show through white, print 2026-11-16)
DEBOSS = 0.5
OUT = "out"


def export(M, name):
    t = to_tm(M)
    t = trimesh.util.concatenate([p for p in t.split(only_watertight=False) if abs(p.volume) > 0.01])
    print(f"{name}: vol {t.volume:.1f}, watertight {t.is_watertight}, bbox {np.round(t.bounds, 2).tolist()}")
    t.export(os.path.join(OUT, name + ".stl"))


cap = to_manifold(trimesh.load(os.path.join(OUT, "cap10.stl")))
# ---- logo inlay
full = cs_to_shapely(cap.slice(1.0))          # plate with the window
face = cs_to_shapely(cap.slice(0.25))         # plate with window + logo
logo = full.difference(face).buffer(0)
logo = unary_union([p for p in getattr(logo, "geoms", [logo]) if p.area > 0.05]).buffer(LOGO_GROW).intersection(full)
print(f"logo: {len(getattr(logo, 'geoms', [logo]))} pieces, area {logo.area:.1f} mm2")
body = (cap + prism(logo, 0, DEBOSS + 0.05)) - prism(logo, -1, INLAY)
inlay = prism(logo, 0, INLAY)
# ---- bumps lower
PLATE, AX = 1.68, 0.0
for ang in (72.0, -72.0):
    x, y = 11.0 * np.cos(np.radians(ang)), 11.0 * np.sin(np.radians(ang))
    piece = cap ^ cyl(x, y, 2.9, PLATE, 4.0)
    print(f"bump at {ang}: top z {piece.bounding_box()[5]:.2f}")
    body = body - cyl(x, y, 2.9, PLATE, 4.0) + cyl(x, y, 2.9, PLATE - 0.3, PLATE)
    body = body + (piece.translate((0, 0, -BUMP_DROP)) - cyl(x, y, 3.0, -1, PLATE))
export(body, "cap_v2_body")
export(inlay, "cap_v2_logo")
# ---- base pin
base = to_manifold(trimesh.load(os.path.join(OUT, "base.stl")))
px = 2.87
ring = cyl(px, 0, 3.6, 1.6, 6.5) - cyl(px, 0, PIN_D / 2, 1.0, 7.0, 128)
base = base - ring
# ---- floor relief: the disc rests only on a ring right under the bumps (r 9.5-12.5, original
# floor height, so the click squeeze is unchanged); the rest of the floor under the disc is
# FLOOR_RELIEF lower, so the disc no longer rubs on its whole face.
FLOOR = 1.68
relief = (cyl(px, 0, 33.4, FLOOR - FLOOR_RELIEF, FLOOR + 0.5, 256) - cyl(px, 0, 4.2, 0, 3, 96)) \
    - (cyl(px, 0, RING[1], 0, 3, 256) - cyl(px, 0, RING[0], 0, 3, 256))
relief = relief - cyl(px, 0, 3.6, 0, 8)          # keep the pin root
# only remove what is above the relief floor and below the old floor top (do not touch the wall)
relief = relief ^ cyl(px, 0, 40, FLOOR - FLOOR_RELIEF, FLOOR + 0.001, 256)
base = base - relief
export(base, "base_v2")
