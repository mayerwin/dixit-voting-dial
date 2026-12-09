"""Check, on the built STLs, that no black number shows at the finger cutout and that only one number shows in the window.
py -3 verify_hidden.py [out_dir] [cap_body_name] [numbers_name] [scale]"""
import sys, numpy as np, trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely import affinity
from sections import to_manifold, cs_to_shapely
d = sys.argv[1] if len(sys.argv) > 1 else "out"
capn = sys.argv[2] if len(sys.argv) > 2 else "cap_v2_body"
numn = sys.argv[3] if len(sys.argv) > 3 else "disc10_numbers"
S = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
cap = to_manifold(trimesh.load(f"{d}/{capn}.stl"))
top = cap.bounding_box()[5]
fp = unary_union([cs_to_shapely(cap.slice(z)).buffer(0) for z in np.arange(0.05, top, 0.2)])
ext = unary_union([Polygon(p.exterior) for p in getattr(fp, "geoms", [fp])])
win = max([Polygon(h) for p in getattr(fp, "geoms", [fp]) for h in p.interiors], key=lambda p: p.area)
unc = Point(0, 0).buffer(33.25 * S, 512).difference(ext)
nums = to_manifold(trimesh.load(f"{d}/{numn}.stl"))
z = nums.bounding_box()[5] - 0.05
nf = cs_to_shapely(nums.slice(z))
nf = unary_union([p for p in getattr(nf, "geoms", [nf]) if p.area > 0.01])
# the cap is flipped onto the disc in the assembly (mirror y); the window is at -x either way
unc_m, win_m = affinity.scale(unc, 1, -1, origin=(0, 0)), affinity.scale(win, 1, -1, origin=(0, 0))
cut_min, win_in = 1e9, 1e9
for i in range(10):
    q = affinity.rotate(nf, 36 * i - 90, origin=(0, 0))   # numbers sit at 90 - 36 i: bring one to 0 deg (cutout) and its opposite to 180 (window)
    cut_min = min(cut_min, q.distance(unc_m) if not q.intersects(unc_m) else -1)
    # neighbours: glyph pieces whose centre is not on the window's number (|angle| < 162 deg)
    nb = [p for p in getattr(q, "geoms", [q]) if abs(np.degrees(np.arctan2(p.centroid.y, p.centroid.x))) < 162]
    win_in = min(win_in, min(p.distance(win_m) for p in nb))
print(f"{d}: black at the cutout: {'NONE, nearest ' + format(cut_min, '.2f') + ' mm under the cap' if cut_min >= 0 else 'VISIBLE'}; neighbours stay {win_in:.2f} mm outside the window")
