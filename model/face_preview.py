"""What the logo face will look like, from the sliced G-code: the first two layers' extrusions of one
filament (a gap in layer 1 shows layer 2's colour), each bead drawn at its own LINE_WIDTH, seen from
the visible (bed) side. The slicer may turn the part on the bed: the turn is found by fitting the model.
py -3 face_preview.py <out.png> <gcode.3mf> <logo.stl> <title> [<gcode.3mf> <logo.stl> <title> ...]
Red line: the modelled logo outline (cap_logo.stl), aligned on the printed area's centroid.
"""
import sys, re, zipfile, math, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapely import affinity
from sections import to_manifold, cs_to_shapely

NUM = re.compile(r"([XYZEIJ])(-?[\d.]+)")


def first_layers(path, tool="T1", n=2, only=None):
    """beads of `tool` on layers 1..n (or on layer `only` alone), as one shapely geometry in bed coordinates"""
    g = zipfile.ZipFile(path).read("Metadata/plate_1.gcode").decode("utf-8", "replace").splitlines()
    x = y = 0.0; t = None; w = 0.4; nz = 0; feat = ""; beads = []
    for ln in g:
        if ln.startswith("; Z_HEIGHT:"):
            nz += 1
            if nz > (only or n): break
            continue
        if ln.startswith("; LINE_WIDTH:"): w = float(ln.split(":")[1]); continue
        if ln.startswith("; FEATURE:"): feat = ln.split(":")[1].strip(); continue
        m = re.match(r"^(T\d+)(\s|$)", ln)
        if m: t = m.group(1); continue
        if not ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        a = dict((k, float(v)) for k, v in NUM.findall(ln.split(";")[0]))
        nx, ny = a.get("X", x), a.get("Y", y)
        if (nz == only if only else nz >= 1) and t == tool and a.get("E", 0) > 0 and not feat.startswith(("Prime", "Wipe")):
            if ln.startswith(("G2", "G3")):          # arc: centre at start + (I, J)
                cx, cy = x + a.get("I", 0), y + a.get("J", 0)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                cw = ln.startswith("G2")
                if cw and a1 >= a0: a1 -= 2 * math.pi
                if not cw and a1 <= a0: a1 += 2 * math.pi
                r = math.hypot(x - cx, y - cy)
                pts = [(cx + r * math.cos(v), cy + r * math.sin(v)) for v in np.linspace(a0, a1, 24)]
            else:
                pts = [(x, y), (nx, ny)]
            beads.append(LineString(pts).buffer(w / 2, 8))
        x, y = nx, ny
    return unary_union(beads)


def view(g):
    """bed coords -> as seen on the finished cap (window up): (x, y) -> (-y, -x)"""
    return affinity.affine_transform(g, [0, -1, -1, 0, 0, 0])


def draw(ax, g, **kw):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon": continue
        ax.fill(*p.exterior.xy, **kw)
        for h in p.interiors: ax.fill(*h.xy, color="#161616")


out, rest = sys.argv[1], sys.argv[2:]
sets = [rest[i:i + 3] for i in range(0, len(rest), 3)]
fig, axs = plt.subplots(len(sets), 1, figsize=(11, 4.4 * len(sets)), facecolor="#161616")
for ax, (gc, stl, title) in zip(np.atleast_1d(axs), sets):
    bed = first_layers(gc)
    mdl = view(cs_to_shapely(to_manifold(trimesh.load(stl)).slice(0.05)))   # model coords = bed coords turned + shifted
    def fit(p):                                             # bed -> seen-from-outside, turned by p[0] deg, model shifted by p[1:]
        q = view(affinity.rotate(bed, p[0], origin=bed.centroid))
        m = affinity.translate(mdl, q.centroid.x - mdl.centroid.x + p[1], q.centroid.y - mdl.centroid.y + p[2])
        return q, m, q.intersection(m).area / q.union(m).area
    a0 = max(range(0, 360, 3), key=lambda a: fit((a, 0, 0))[2])   # the arranger may turn the part by any angle
    from scipy.optimize import minimize
    r = minimize(lambda p: -fit(p)[2], (a0, 0, 0), method="Nelder-Mead",
                 options=dict(xatol=0.005, fatol=1e-5, initial_simplex=[(a0, 0, 0), (a0 + 2, 0, 0), (a0, 0.2, 0), (a0, 0, 0.2)]))
    pr, mdl, _ = fit(r.x)
    print(f"{title}: IoU printed vs model {-r.fun:.3f}")
    ax.set_facecolor("#161616")
    draw(ax, pr, color="#f2f2f2")
    for p in getattr(mdl, "geoms", [mdl]):
        ax.plot(*p.exterior.xy, color="#ff3b30", lw=0.5)
        for h in p.interiors: ax.plot(*h.xy, color="#ff3b30", lw=0.5)
    b = pr.bounds
    ax.set_xlim(b[0] - 0.6, b[2] + 0.6); ax.set_ylim(b[1] - 0.6, b[3] + 0.6)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{title}   (first 2 layers as sliced; red = model)", color="white", fontsize=11)
plt.tight_layout()
plt.savefig(out, dpi=170, facecolor="#161616")
print("wrote", out)
