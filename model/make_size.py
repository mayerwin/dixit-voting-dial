"""Scaled set of the final dial for one nozzle: py -3 make_size.py <scale> <nozzle 0.2|0.4>
e.g. py -3 make_size.py 0.80 0.4  ->  out_s080_n04/ (STLs + params.json with the layer heights to slice with)

Input: the full-size final parts in out/ (dial10.py v4 layout + case_v2.py).
Everything is scaled uniformly (as the community scaled the original: the snap, detent and
proportions stay similar). What must NOT scale is rebuilt in absolute mm after scaling, on the
nozzle's layer grid so every inlay is a whole number of layers:
  * disc: its thickness stays 2.9*S; the disc is sliced with a layer height tuned so its top lands
    exactly on a layer (disc_layer in params.json), and the number inlay is exactly 2 of those layers
  * logo inlay on the cap's bed face: the first grid height >= 0.6 mm (white over black needs it)
  * logo slivers: grown back to 0.05 mm per side after scaling
  * pin / disc-hole clearance: 0.185 mm radial, as in case v2 (pin D = hole D - 0.37)
  * floor relief under the disc: 0.2 mm, bearing ring under the bumps (radii scaled)
  * finger cutout (cap and base, kept matching): its edge moves in by just enough that the
    number opposite the window stays CUT_MARGIN under the cap (option E digits reach 0.8 mm past
    the original edge at full size). Margin absolute: disc play 0.185 + registration + print error.
VER=v7 (default; v6.4 for the v6 case fix, see the window section): the cap logo is the redrawn Dixit lettering, version J (logo/dixit-logo-J_10.6mm.wkb, drawn for
the Dixit card board, 2026-11-23: G with the D and X gaps opened for a 0.2 nozzle). VER=v5 uses version G.
Both are scaled to the v4 logo's height (15.07 mm full size) and centred where the v4 logo was; output
out_<ver>_s<pct>_n<nz>/. VER=v4 rebuilds v4 (original logo) into out_s<pct>_n<nz>/.
"""
import os, sys, json, math, numpy as np, trimesh
import manifold3d as mf
from shapely.ops import unary_union
from shapely.geometry import Point, Polygon
from shapely import affinity, wkb
from sections import to_manifold, cs_to_shapely
from case_v2 import prism, cyl  # helper functions (case_v2 rebuilds the full-size case on import)

S = float(sys.argv[1])
NOZZLE = sys.argv[2] if len(sys.argv) > 2 else "0.2"
GRID = {"0.2": (0.10, 0.10), "0.4": (0.20, 0.12)}[NOZZLE]   # (first layer, layer) of the process used
H0, H = GRID
HOLE_D = 6.87            # disc centre hole, full size
PIN_CLEAR = 0.37         # diametral, absolute
RELIEF = 0.2
LOGO_MIN = 0.6
CUT_MARGIN = float(os.environ.get("CUT_MARGIN", 0.5))
VER = os.environ.get("VER", "v7")
LOGO_FILE = os.path.join("logo", {"v5": "dixit-logo-G_10.6mm.wkb"}.get(VER, "dixit-logo-J_10.6mm.wkb"))   # MultiPolygon, y up, reads +x
OUT = ("out_" if VER == "v4" else f"out_{VER}_") + f"s{round(S*100):03d}_n{NOZZLE.replace('.', '')}"
os.makedirs(OUT, exist_ok=True)

T = 2.9 * S                                    # disc thickness
n_disc = round((T - H0) / H)
DISC_H = round((T - H0) / n_disc, 4)          # layer height that puts the disc top exactly on a layer
NUM_DEPTH = 2 * DISC_H
LOGO_DEPTH = round(H0 + math.ceil((LOGO_MIN - H0) / H - 1e-9) * H, 3)
# bed-face edge chamfer (v6.1, 2026-11-24): the first layers squish wider than the part and, with elephant-foot
# compensation off (it would thin the logo), the lip peeled off along the edges of the PLA case. Inset the outer
# contours (not the logo) by CHAMFER[0] on layer 1 and CHAMFER[1] on layer 2.
CHAMFER = (0.2, 0.1) if VER not in ("v4", "v5", "v6") else (0, 0)


def load(name):
    return to_manifold(trimesh.load(os.path.join("out", name + ".stl")))


def footprint(M, z):
    g = cs_to_shapely(M.slice(z))
    return unary_union([p for p in getattr(g, "geoms", [g]) if p.area > 0.01])


def export(M, name):
    me = M.to_mesh()
    t = trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)
    t = trimesh.util.concatenate([p for p in t.split(only_watertight=False) if abs(p.volume) > 0.005])
    print(f"{name}: vol {t.volume:.1f}, watertight {t.is_watertight}, size {np.round(t.extents, 2).tolist()}")
    t.export(os.path.join(OUT, name + ".stl"))


def scale2d(g, s):
    return affinity.scale(g, s, s, origin=(0, 0))


def thin_share(g, w):
    """share of the area in strokes narrower than w"""
    o = g.buffer(-w / 2).buffer(w / 2)
    return 100 * (1 - o.area / g.area)


# ---------------- disc
body, nums = load("disc10_body"), load("disc10_numbers")
num_fp = footprint(nums, 2.8)
disc = (body + nums).scale((S, S, S))
nfp = scale2d(num_fp, S)
nfp = unary_union([p for p in getattr(nfp, "geoms", [nfp]) if p.area > 0.01])

# window + numbers toward the centre (v6.3, 2026-11-25). The disc's wavy edge dips to its lowest radius between
# bumps; the window's outer edge reached past that dip (by 0.27 / 0.30 / 0.38 mm at 70 / 80 / 100 %), plus the
# disc's 0.185 mm play on the pin, so seen at an angle a dark sliver showed above the number (seen on a print).
# Both move in by WIN_SHIFT: at least 0.5 mm, more if needed to keep WIN_MARGIN of white under the edge.
# VER=v6.4 (2026-11-25, print/v6): only the window moves, for v6 discs already printed;
# each number then sits about 0.6 mm off-centre, toward the outer edge, still >= 0.5 mm inside the window.
# VER=v7 (print/v7; v6.3 was the same model): window and numbers together, numbers centred.
WIN_MARGIN = 0.1
cap0 = (load("cap_v2_body") + load("cap_v2_logo")).scale((S, S, S))
_pp = max(getattr(footprint(cap0, 1.0 * S), "geoms", [footprint(cap0, 1.0 * S)]), key=lambda p: p.area)
WIN0 = max([Polygon(i) for i in _pp.interiors], key=lambda q: q.centroid.distance(Point(0, 0)))   # cap frame
_wc = np.array(WIN0.centroid.coords[0]); WIN_R = math.sqrt(WIN0.area / math.pi); WIN_U = _wc / np.linalg.norm(_wc)
_dfp = max(getattr(footprint(disc, T / 2), "geoms", [footprint(disc, T / 2)]), key=lambda p: p.area)
DISC_DIP = float(np.hypot(*np.array(_dfp.exterior.coords).T).min())
_need = np.linalg.norm(_wc) + WIN_R - (DISC_DIP - PIN_CLEAR / 2) + WIN_MARGIN
WIN_SHIFT = 0.0 if VER in ("v4", "v5", "v6", "v6.1") else max(0.5, round(math.ceil(_need * 100) / 100, 2))
NUM_SHIFT = 0.0 if VER == "v6.4" else WIN_SHIFT
if NUM_SHIFT:
    comps = list(getattr(nfp, "geoms", [nfp]))
    ang = np.array([math.atan2(p.centroid.y, p.centroid.x) for p in comps])
    ph = math.atan2(np.sin(ang * 10).mean(), np.cos(ang * 10).mean()) / 10          # numbers sit every 36 deg
    moved = []
    for p, a in zip(comps, ang):
        c = ph + round((a - ph) / (2 * math.pi / 10)) * (2 * math.pi / 10)             # this number's own axis
        moved.append(affinity.translate(p, -NUM_SHIFT * math.cos(c), -NUM_SHIFT * math.sin(c)))
    nfp = unary_union(moved)
print(f"  window: outer edge r {np.linalg.norm(_wc) + WIN_R:.2f}, disc edge dip r {DISC_DIP:.2f} (play {PIN_CLEAR/2}); "
      f"window in by {WIN_SHIFT} mm, numbers by {NUM_SHIFT} -> {DISC_DIP - PIN_CLEAR/2 - (np.linalg.norm(_wc) + WIN_R - WIN_SHIFT):.2f} mm of disc under the edge")
export(disc - prism(nfp, T - NUM_DEPTH, T + 1), "disc_body")
export(prism(nfp, T - NUM_DEPTH, T), "disc_numbers")
lw = 0.22 if NOZZLE == "0.2" else 0.42
print(f"  numbers: {n_disc + 1} layers ({H0} then {DISC_H}), inlay {NUM_DEPTH:.3f}; "
      f"strokes under {lw} mm (one line) = {thin_share(nfp, lw):.1f}% of area")

# ---------------- finger cutout
def outline(M, z, axis):
    g = cs_to_shapely(M.slice(z))
    return max([Polygon(p.exterior) for p in getattr(g, "geoms", [g])], key=lambda p: p.area)


def outside(ol, axis):
    """everything around the part: an outer ring plus the finger cutout"""
    return Point(*axis).buffer(45 * S, 512).difference(ol)


def cut_fill(ol, axis, d):
    """strip of width d along the finger cutout's edge (inside the outline's hull, facing +x from the axis)"""
    out = outside(ol, axis)
    sector = Polygon([axis, (axis[0] + 60, axis[1] - 60), (axis[0] + 60, axis[1] + 60)])
    f = out.difference(out.buffer(-d, 256)).intersection(ol.convex_hull).intersection(sector)
    f = unary_union([p for p in getattr(f, "geoms", [f]) if p.area > 0.05])
    return f.buffer(0.02).intersection(ol.convex_hull).intersection(sector)   # 0.02 overlap into the part


def edge_r(ol, axis):
    """radius of the cutout edge straight out from the axis (+x)"""
    for r in np.arange(20 * S, 40 * S, 0.01):
        if not ol.contains(Point(axis[0] + r, axis[1])):
            return r


cb, cl = load("cap_v2_body"), load("cap_v2_logo")
cap = (cb + cl).scale((S, S, S))
if WIN_SHIFT:   # close the old window through the plate, cut it again WIN_SHIFT closer to the centre
    cap = cap + prism(WIN0.buffer(0.02, 64), 0, 1.68 * S)
    cap = cap - prism(affinity.translate(WIN0, *(-WIN_SHIFT * WIN_U)), -1, 1.68 * S + 0.5)
cap_ol = outline(cap, 1.0 * S, (0, 0))
cap_ol_asm = affinity.scale(cap_ol, 1, -1, origin=(0, 0))        # the cap is flipped onto the disc
nums_near = []
for i in range(10):                                               # every detent position: number i at the cutout (0 deg)
    q = affinity.rotate(nfp, 36 * i - 90, origin=(0, 0))
    nums_near += [p for p in getattr(q, "geoms", [q]) if abs(np.degrees(np.arctan2(p.centroid.y, p.centroid.x))) < 25]
nums_near = unary_union(nums_near)
out_asm = outside(cap_ol_asm, (0, 0))
lo, hi = 0.0, 3.0
for _ in range(30):                                              # smallest d that keeps CUT_MARGIN between numbers and the opening
    mid = (lo + hi) / 2
    if out_asm.buffer(-mid, 256).distance(nums_near) >= CUT_MARGIN: hi = mid
    else: lo = mid
CUT_D = round(hi + 0.005, 2)
r0 = edge_r(cap_ol, (0, 0))
cap = cap + prism(cut_fill(cap_ol, (0, 0), CUT_D), 0, 1.68 * S)
print(f"  finger cutout: edge in by {CUT_D} mm (r {r0:.2f} -> {r0 + CUT_D:.2f}); disc face exposed at its middle "
      f"{33.25*S - r0:.2f} -> {33.25*S - r0 - CUT_D:.2f} mm")

# ---------------- cap
plate = footprint(cap, 1.68 * S * 0.6)                     # plate outline at mid-plate (window cut out)
if VER == "v4":
    logo_fp = scale2d(footprint(cl, 0.2), S).buffer(0.05 * (1 - S))      # back to ~0.05 mm growth per side
else:
    c10 = to_manifold(trimesh.load(os.path.join("out", "cap10.stl")))     # v4 logo as modelled (deboss, not grown)
    old = cs_to_shapely(c10.slice(1.0)).difference(cs_to_shapely(c10.slice(0.25))).buffer(0)
    ob = unary_union([p for p in getattr(old, "geoms", [old]) if p.area > 0.05]).bounds
    new = wkb.loads(open(LOGO_FILE, "rb").read())
    nb = new.bounds
    k = (ob[2] - ob[0]) / (nb[3] - nb[1])                   # same letter height as v4 (word runs along y on the cap)
    # (x, y) -> (-k y, -k x): letter tops toward the window (-x), mirrored because it is read from the bed face
    full = affinity.affine_transform(new, [0, -k, -k, 0, 0, 0])
    fb = full.bounds
    full = affinity.translate(full, (ob[0] + ob[2] - fb[0] - fb[2]) / 2, (ob[1] + ob[3] - fb[1] - fb[3]) / 2)
    raw = scale2d(full, S)
    raw = unary_union([p for p in getattr(raw, "geoms", [raw]) if p.area > 0.05])   # drop specks
    logo_fp = raw.buffer(0.05)                                 # +0.05 mm per side, as v2-v4
    pp = max(getattr(plate, "geoms", [plate]), key=lambda p: p.area)
    print(f"  logo {VER}: {(nb[3]-nb[1])*k*S:.2f} x {(nb[2]-nb[0])*k*S:.2f} mm (v4 {(ob[2]-ob[0])*S:.2f} x {(ob[3]-ob[1])*S:.2f}); "
          f"gap to window {raw.distance(Polygon(pp.interiors[0])):.2f} mm, to plate edge {raw.distance(pp.exterior):.2f} mm; "
          f"drawn strokes under 0.22 / 0.42 mm = {thin_share(raw, 0.22):.1f} / {thin_share(raw, 0.42):.1f}% of area")
logo_fp = logo_fp.intersection(plate)
def chamfer(body, solid):
    """cut the bed-face edge ring of `solid`'s outline (logo filled) out of `body`, layer by layer"""
    for (z0, z1), d in zip(((-1, H0), (H0, H0 + H)), CHAMFER):
        if d <= 0: continue
        fp = footprint(solid, (max(z0, 0) + z1) / 2)
        ring = fp.buffer(1.0, 32).difference(fp.buffer(-d, 32).simplify(0.002))   # reaches past the wall: no coplanar faces
        body = body - prism(ring, z0, z1)
    return body


export(chamfer(cap - prism(logo_fp, -1, LOGO_DEPTH), cap), "cap_body")
export(prism(logo_fp, 0, LOGO_DEPTH), "cap_logo")
# zone around the letters, logo layers only: slice_v6.sh makes it a modifier with fewer gold walls, so the gold
# bottom-surface lines run up to the letters instead of a ring of walls (2026-11-24)
export(prism(logo_fp.buffer(2.0, 32).intersection(plate).difference(logo_fp), 0, LOGO_DEPTH), "logo_zone")   # gold only: the letters keep their walls
print(f"  logo: plate {1.68*S:.2f} mm, inlay {LOGO_DEPTH} ({H0} + {round((LOGO_DEPTH-H0)/H)} x {H}), "
      f"strokes under {lw} mm = {thin_share(logo_fp, lw):.1f}% of area")

# ---------------- base (from the original base, so the relief and pin are rebuilt at absolute values)
base = load("base").scale((S, S, S))
px, floor = 2.87 * S, 1.68 * S
pin_d = HOLE_D * S - PIN_CLEAR
base = base - (cyl(px, 0, 3.6 * S, floor - 0.08, 6.5, 128) - cyl(px, 0, pin_d / 2, 0, 7, 128))
base = base + prism(cut_fill(outline(base, 0.5 * S, (px, 0)), (px, 0), CUT_D), 0, floor - RELIEF)   # cutout matches the cap
rel = (cyl(px, 0, 33.4 * S, floor - RELIEF, floor + 0.001, 256) - cyl(px, 0, 4.2 * S, -1, 3, 96)) \
    - (cyl(px, 0, 12.5 * S, -1, 3, 256) - cyl(px, 0, 9.5 * S, -1, 3, 256))
export(chamfer(base - rel, base - rel), "base")
print(f"  base: floor {floor:.2f} (relief to {floor-RELIEF:.2f}), pin D {pin_d:.2f} vs disc hole {HOLE_D*S:.2f}")
prm = json.load(open(os.path.join("out", "params.json")))
dig, ten, win = prm["digit_h"] * S, prm["ten_h"] * S, prm["win_d"] * S
print(f"size {S}: case {75.4*S:.1f} mm, digits {dig:.1f} mm ('10' {ten:.1f}), window D {win:.1f}")
json.dump(dict(scale=S, nozzle=NOZZLE, cutout_in=CUT_D, first_layer=H0, case_layer=H, disc_layer=DISC_H, num_depth=round(NUM_DEPTH, 4),
               logo_depth=LOGO_DEPTH, pin_d=round(pin_d, 3), digit_h=round(dig, 2), ten_h=round(ten, 2),
               win_d=round(win, 2), case_mm=round(75.4 * S, 1)), open(os.path.join(OUT, "params.json"), "w"), indent=1)
