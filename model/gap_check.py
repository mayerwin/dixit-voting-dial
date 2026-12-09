"""Do the logo's two narrow gaps (D lobe to stem, X lobe drop to branch) stay open in the slice?
py -3 gap_check.py <out.png> <logo.wkb> <ver> <pct>:<nz> [...]   e.g. gap_check.py g.png logo/dixit-logo-J_10.6mm.wkb v6 100:02 070:02

The gap width (narrowest distance between its two sides, in a small disc around the gap) is measured on:
the logo as drawn (scaled to the dial), the inlay model sent to the slicer (+0.05 mm per side), and the
white beads of every logo layer in the G-code (each bead at its LINE_WIDTH). Also: the share of the gap
that the black filament fills on layer 1 (the rest is left empty). Writes a zoom of each gap on layer 1.
"""
import sys, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import wkb, affinity
from shapely.geometry import Point
from scipy.optimize import minimize
from sections import to_manifold, cs_to_shapely

exec(open("face_preview.py", encoding="utf-8").read().split("out, rest")[0])   # first_layers(), view(), draw()

out, logo_file, ver, sets = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
logo = wkb.loads(open(logo_file, "rb").read())
parts = sorted(logo.geoms, key=lambda p: p.centroid.x)
D = parts[0]                                                   # leftmost part
X = max(parts, key=lambda p: p.area if -4 < p.centroid.x < 8 else 0)


def slot(part, near):
    """the narrow gap inside a part: what a 0.25 mm closing adds (logo frame, 10.6 mm tall), nearest `near`"""
    s = part.buffer(0.25, 64).buffer(-0.25, 64).difference(part)
    return min([g for g in getattr(s, "geoms", [s]) if g.area > 1e-4], key=lambda g: g.distance(Point(near)))


def narrowest(part, sl, R=0.6):
    """the gap's narrowest point (logo frame): middle of the nearest points of its two sides near the slot"""
    from shapely.ops import nearest_points
    c = sl.centroid
    g = part.intersection(c.buffer(R, 64))
    a, b = sorted([p for p in getattr(g, "geoms", [g]) if p.area > 1e-5], key=lambda p: p.distance(c))[:2]
    pa, pb = nearest_points(a, b)
    return Point((pa.x + pb.x) / 2, (pa.y + pb.y) / 2), pa.distance(pb)


GAPS = [(n, *narrowest(p, slot(p, near))) for n, p, near in
        (("D lobe to stem", D, (-12.6, 0.5)), ("X drop to branch", X, (1.0, 1.75)))]
R_LOGO = 0.4                                                    # disc radius around the gap, logo frame (10.6 mm tall)
for n, c, w in GAPS: print(f"{n}: at ({c.x:.2f}, {c.y:.2f}) in the 10.6 mm frame, {w:.3f} mm wide as drawn")


def width(geom, c, R):
    """narrowest distance between the gap's two sides: the two pieces of geom inside a disc of radius R nearest c"""
    g = geom.intersection(Point(c).buffer(R, 64))
    pcs = sorted([p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-5],
                 key=lambda p: p.distance(Point(c)))
    return pcs[0].distance(pcs[1]) if len(pcs) >= 2 else 0.0


rows, panels = [], []
for st in sets:
    pct, nz = st.split(":")
    S = int(pct) / 100
    tag = f"{int(pct)} % / {nz[0]}.{nz[1]}"
    gc = f"../print/{ver}/dixit-dial10-{ver}-s{pct}_case_PETG-black-white-logo_H2C-{nz[0]}.{nz[1]}_{__import__('os').environ.get('PLATE','PEI')}.gcode.3mf"
    mdl = view(cs_to_shapely(to_manifold(trimesh.load(f"out_{ver}_s{pct}_n{nz}/cap_logo.stl")).slice(0.05)))
    nlog = 6 if nz == "02" else 5
    wl = [first_layers(gc, "T1", only=L) for L in range(1, nlog + 1)]
    b1 = first_layers(gc, "T0", only=1)
    org = wl[0].centroid

    def fit(p):                                                # bed -> seen-from-outside frame, model shifted onto it
        q = view(affinity.rotate(wl[0], p[0], origin=org))
        m = affinity.translate(mdl, q.centroid.x - mdl.centroid.x + p[1], q.centroid.y - mdl.centroid.y + p[2])
        return m, q.intersection(m).area / q.union(m).area
    a0 = max(range(0, 360, 3), key=lambda a: fit((a, 0, 0))[1])
    r = minimize(lambda p: -fit(p)[1], (a0, 0, 0), method="Nelder-Mead",
                 options=dict(xatol=0.003, fatol=1e-6, initial_simplex=[(a0, 0, 0), (a0 + 2, 0, 0), (a0, 0.2, 0), (a0, 0, 0.2)]))
    m, iou = fit(r.x)
    T = lambda g: view(affinity.rotate(g, r.x[0], origin=org))
    W, B = [T(g) for g in wl], T(b1)
    k = (m.bounds[3] - m.bounds[1] - 0.1) / (logo.bounds[3] - logo.bounds[1])   # model = drawn x k, grown 0.05
    lb = affinity.scale(logo, k, k, origin=(0, 0)).bounds
    L2V = lambda g: affinity.translate(affinity.scale(g, k, k, origin=(0, 0)),
                                       (m.bounds[0] + m.bounds[2] - lb[0] - lb[2]) / 2, (m.bounds[1] + m.bounds[3] - lb[1] - lb[3]) / 2)
    raw = L2V(logo)
    for name, s, _ in GAPS:
        c = L2V(s); c = (c.x, c.y); R = R_LOGO * k
        w_raw, w_mdl = width(raw, c, R), width(m, c, R)
        ws = [width(w, c, R) for w in W]
        gap = Point(c).buffer(max(w_mdl, 0.05) * 0.5 + 0.02).difference(m)    # the gap near its narrowest place
        blk = 100 * gap.intersection(B).area / max(gap.area, 1e-9)
        rows.append((tag, name, w_raw, w_mdl, ws, blk, iou))
        panels.append((f"{tag}: {name}", W[0], B, m, raw, c))

print(f"{'set':12} {'gap':18} {'drawn':>6} {'model':>6}  white beads per logo layer (mm)          black fills (layer 1)")
for tag, name, a, b, ws, blk, iou in rows:
    print(f"{tag:12} {name:18} {a:6.3f} {b:6.3f}  {' '.join(f'{w:.3f}' for w in ws):40}  {blk:3.0f} %   (fit {iou:.3f})")

n = len(panels)
fig, axs = plt.subplots(2, (n + 1) // 2, figsize=(3.2 * ((n + 1) // 2), 7), facecolor="#161616")
for ax, (title, w, b, m, raw, c) in zip(axs.T.flat, panels):
    ax.set_facecolor("#161616")
    draw(ax, b, color="#5a5a5a"); draw(ax, w, color="#f2f2f2")
    for g, col in ((m, "#ff3b30"), (raw, "#30a0ff")):
        for p in getattr(g, "geoms", [g]):
            ax.plot(*p.exterior.xy, color=col, lw=0.8)
            for h in p.interiors: ax.plot(*h.xy, color=col, lw=0.8)
    ax.set_xlim(c[0] - 0.9, c[0] + 0.9); ax.set_ylim(c[1] - 0.9, c[1] + 0.9); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, color="white", fontsize=8)
fig.suptitle("Layer 1 as sliced: white = logo beads, grey = black beads, dark = nothing printed. "
             "Blue = drawn, red = inlay model (+0.05/side). Each box 1.8 mm.", color="white", fontsize=9)
plt.tight_layout(); plt.savefig(out, dpi=150, facecolor="#161616"); print("wrote", out)
