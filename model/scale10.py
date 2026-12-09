"""Theory: how much bigger must the dial be to carry 10 numbers at the same glyph size?

Original (7 numbers): glyphs ~14.2 mm tall, ring centroid R0 ~21.9 mm, window D 20.1 at
22.2 mm from the axis, shell D 75.4. Glyphs and window keep their size in mm; we look for
the smallest ring radius R where 10 numbers keep the original clearances:
  * own glyph inside the window with the original inner margin (decides the window size
    for the wide "10")
  * neighbours outside the window by the original outer margin
  * glyph-to-glyph gap >= original minimum
The rim margin (glyph outer edge -> shell edge) is kept in mm, so D = 2 * (R_out + rim).
Everything scales linearly, so the ratio D10 / D7 holds at any overall scale (e.g. 55 mm).
"""
import pickle, numpy as np
from shapely.geometry import Point
from shapely import affinity
from shapely.ops import unary_union

G = pickle.load(open("glyphs_orig.pkl", "rb"))
G = [p for p in G if p.area > 20]  # drop the detent holes
ang = lambda p: (np.degrees(np.arctan2(p.centroid.x, p.centroid.y)) + 360) % 360
G = sorted(G, key=lambda p: (ang(p) + 30) % 360)
up = []
for p in G:
    a = np.degrees(np.arctan2(p.centroid.x, p.centroid.y))
    q = affinity.rotate(p, a, origin=(0, 0))
    up.append(affinity.translate(q, -q.centroid.x, 0))
R0 = np.mean([q.centroid.y for q in up])
W_C, W_D = 22.2, 20.1
SHELL_R = 37.7
r_out0 = max(q.bounds[3] for q in up)
rim = SHELL_R - r_out0


def ring(glyphs, R, n):
    out = []
    for i, q in enumerate(glyphs):
        q = affinity.translate(q, 0, R - R0)
        out.append(affinity.rotate(q, -360 * i / n, origin=(0, 0)))
    return out


def margins(glyphs, R, n, wd, wc):
    pl = ring(glyphs, R, n)
    best_in, best_out, gap = 1e9, 1e9, 1e9
    for i in range(n):
        w = affinity.rotate(Point(0, wc + R - R0).buffer(wd / 2, 256), -360 * i / n, origin=(0, 0))
        best_in = min(best_in, w.exterior.distance(pl[i]) if w.contains(pl[i]) else -1)
        for j in (i - 1, (i + 1) % n):
            d = w.distance(pl[j])
            best_out = min(best_out, d if d > 0 else -pl[j].intersection(w).area)
        gap = min(gap, pl[i].distance(pl[(i + 1) % n]))
    return best_in, best_out, gap


m_in0, m_out0, gap0 = margins(up, R0, 7, W_D, W_C)
print(f"original: ring R {R0:.2f}, glyph height {up[0].bounds[3]-up[0].bounds[1]:.1f}, "
      f"window in-margin {m_in0:.2f}, out-margin {m_out0:.2f}, min gap {gap0:.2f}, rim {rim:.2f}")

six = up[5]
nine = affinity.rotate(six, 180, origin=six.centroid)
eight = six
zero = six.convex_hull
one = up[0]
w1 = one.bounds[2] - one.bounds[0]
w0 = zero.bounds[2] - zero.bounds[0]
k = 1.0
ten = unary_union([affinity.translate(one, -(w0 + k) / 2, 0), affinity.translate(zero, (w1 + k) / 2, 0)])
ten = affinity.translate(ten, -ten.centroid.x, 0)
print(f"'10' width {ten.bounds[2]-ten.bounds[0]:.1f} mm (single digits "
      f"{min(q.bounds[2]-q.bounds[0] for q in up):.1f}-{max(q.bounds[2]-q.bounds[0] for q in up):.1f})")
G10 = up + [eight, nine, ten]

wd10 = W_D
while True:
    w = Point(0, W_C).buffer(wd10 / 2, 256)
    if w.contains(ten) and w.exterior.distance(ten) >= m_in0:
        break
    wd10 += 0.1
print(f"window needed for '10' at the same inner margin: D {wd10:.1f} (orig {W_D})")

for label, wd in [("window kept D20.1", W_D), (f"window D{wd10:.1f}", wd10)]:
    for R in np.arange(R0, 60, 0.1):
        mi, mo, gp = margins(G10, R, 10, wd, W_C)
        if mo >= m_out0 and gp >= gap0:
            D = 2 * (R - R0 + r_out0 + rim)
            print(f"{label}: ring R {R:.1f} -> dial D {D:.1f} mm = x{D/75.4:.3f} of original "
                  f"(out-margin {mo:.2f}, gap {gp:.2f}); from a 55 mm base: {55*D/75.4:.1f} mm")
            break
