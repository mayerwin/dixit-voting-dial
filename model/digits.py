"""Digits 0-9 and "10" in the original dial's typeface.

1-7 are the original glyph outlines (read from the 3MF). The font is unknown (no match among
~850 fonts), so 8, 9 and 0 are derived from the original 6:
  9 = 6 turned 180 deg (as in most serif faces)
  0 = hull of the 6's bowl and the 9's bowl, minus the hull of their two counters
      (same wall weights and stress as the 6)
  8 = lower bowl of the 6 + upper bowl of the 9 (narrowed), joined at the waist
All glyphs are returned upright, bbox-centred at (0, 0), at the original size (mm).
"""
import pickle, numpy as np
from shapely.geometry import Polygon, box
from shapely import affinity
from shapely.ops import unary_union

H_REF = None


def originals():
    G = [p for p in pickle.load(open("glyphs_orig.pkl", "rb")) if p.area > 20]
    G = sorted(G, key=lambda p: ((np.degrees(np.arctan2(p.centroid.x, p.centroid.y)) + 30) % 360))
    out = {}
    for d, p in zip("1234567", G):
        a = np.degrees(np.arctan2(p.centroid.x, p.centroid.y))
        q = affinity.rotate(p, a, origin=(0, 0))
        b = q.bounds
        out[d] = affinity.translate(q, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)
    return out


def bowl_of_six(six):
    """Bowl ring of the 6: outer = hull of the 6 below the counter top + top stroke, inner = counter."""
    counter = Polygon(six.interiors[0])
    cb = counter.bounds
    t_bot = cb[1] - six.bounds[1]              # bowl wall thickness at the bottom
    cut = cb[3] + t_bot * 0.75                  # top of the bowl (thin top wall)
    lower = six.intersection(box(-100, -100, 100, cut))
    outer = lower.convex_hull
    return outer, counter


def build():
    g = originals()
    six = g["6"]
    nine = affinity.rotate(six, 180, origin=(0, 0))
    o6, c6 = bowl_of_six(six)
    o9, c9 = affinity.rotate(o6, 180, origin=(0, 0)), affinity.rotate(c6, 180, origin=(0, 0))
    zero = unary_union([o6, o9]).convex_hull.difference(unary_union([c6, c9]).convex_hull)
    # narrow the 0 a little: a lining 0 is narrower than the 6's bowl
    zero = affinity.scale(zero, 0.92, 1.0, origin=(0, 0))
    # 8: lower bowl of the 6, upper bowl = 9's bowl scaled to 88 %, about its top centre
    H = six.bounds[3] - six.bounds[1]
    base, top = (0, six.bounds[1]), (0, six.bounds[3])
    h6 = o6.bounds[3] - o6.bounds[1]
    sl = 0.545 * H / h6          # lower bowl: 54.5 % of the height, full width
    lo_o = affinity.scale(o6, 1.0, sl, origin=base)
    lo_c = affinity.scale(c6, 1.0, sl, origin=base)
    su = 0.475 * H / h6          # upper bowl: 47.5 %, 88 % wide -> they overlap by 2 % at the waist
    up_o = affinity.scale(o9, 0.88, su, origin=top)
    up_c = affinity.scale(c9, 0.88, su, origin=top)
    eight = unary_union([lo_o, up_o]).difference(unary_union([lo_c, up_c]))
    g["9"], g["0"], g["8"] = nine, zero, eight
    for k in "890":
        b = g[k].bounds
        g[k] = affinity.translate(g[k], -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)
    return g


def ten(g, gap):
    one, zero = g["1"], g["0"]
    w1 = one.bounds[2] - one.bounds[0]
    w0 = zero.bounds[2] - zero.bounds[0]
    t = unary_union([affinity.translate(one, -(w0 + gap) / 2, 0), affinity.translate(zero, (w1 + gap) / 2, 0)])
    b = t.bounds
    return affinity.translate(t, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = build()
    labels = list("1234567890") + ["10"]
    shapes = [g[c] for c in "1234567890"] + [ten(g, 1.2)]
    fig, axs = plt.subplots(1, len(shapes), figsize=(16, 2.4), gridspec_kw={"width_ratios": [s.bounds[2] - s.bounds[0] for s in shapes]})
    for ax, s, l in zip(axs, shapes, labels):
        for poly in getattr(s, "geoms", [s]):
            x, y = poly.exterior.xy
            ax.fill(x, y, color="k")
            for i in poly.interiors:
                x, y = i.xy
                ax.fill(x, y, color="w")
        ax.set_xlim(s.bounds[0] - 0.5, s.bounds[2] + 0.5); ax.set_ylim(-8, 8)
        ax.set_aspect("equal"); ax.axis("off")
        print(l, "w %.2f h %.2f" % (s.bounds[2] - s.bounds[0], s.bounds[3] - s.bounds[1]))
    fig.savefig("digits.png", dpi=90, bbox_inches="tight")
