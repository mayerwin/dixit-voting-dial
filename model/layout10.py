"""Largest digit scale k for 10 numbers on the original-size dial.

Fixed: window D 20.1 at 22.24 mm from the axis (original cap), dimple ring r = DIMPLE_R.
Every glyph is bbox-centred at R = 22.24 (centred in the window), pitch 36 deg.
Constraints: own glyph inside the window by >= M_IN, neighbours outside by >= M_OUT,
glyph inner edge >= dimple edge + 2.6 (as original), glyph-glyph gap >= 1.5.
"""
import numpy as np
from shapely.geometry import Point
from shapely import affinity
import digits

W_R, W_D = 22.24, 20.1
DIMPLE_R, DIMPLE_D = 11.0, 5.0
M_IN, M_OUT = 1.0, 2.0
TEN_GAP = 1.2  # mm between 1 and 0 at full size


def make_ten(g, gap=TEN_GAP, sx=1.0, s=1.0):
    """'10' with the 1-0 gap (mm, full scale), width factor sx and overall size factor s vs single digits."""
    return affinity.scale(digits.ten(g, gap), s * sx, s, origin=(0, 0))


def glyph_list(k, g=None, ten=None):
    g = g or digits.build()
    gl = [g[c] for c in "123456789"] + [ten if ten is not None else digits.ten(g, TEN_GAP)]
    return [affinity.scale(q, k, k, origin=(0, 0)) for q in gl]


def place(gl, R=W_R, phase=0.0):
    """Number i at angle phase + i*36 clockwise from +y, upright = pointing outward."""
    out = []
    for i, q in enumerate(gl):
        q = affinity.translate(q, 0, R)
        out.append(affinity.rotate(q, -(phase + 36 * i), origin=(0, 0)))
    return out


def check(k, g=None, verbose=False):
    gl = place(glyph_list(k, g))
    w = Point(0, W_R).buffer(W_D / 2, 256)
    m_in, m_out, gap, r_in, r_out = 1e9, 1e9, 1e9, 1e9, 0
    for i in range(10):
        wi = affinity.rotate(w, -36 * i, origin=(0, 0))
        m_in = min(m_in, wi.exterior.distance(gl[i]) if wi.contains(gl[i]) else -1)
        for j in (i - 1, (i + 1) % 10):
            m_out = min(m_out, wi.distance(gl[j]))
        gap = min(gap, gl[i].distance(gl[(i + 1) % 10]))
        pts = np.array([c for p in getattr(gl[i], "geoms", [gl[i]]) for c in p.exterior.coords])
        rr = np.hypot(pts[:, 0], pts[:, 1])
        r_in, r_out = min(r_in, rr.min()), max(r_out, rr.max())
    ok = m_in >= M_IN and m_out >= M_OUT and gap >= 1.5 and r_in >= DIMPLE_R + DIMPLE_D / 2 + 2.6
    if verbose:
        print(f"k {k:.3f}: height {14.2*k:.2f} mm, in {m_in:.2f}, out {m_out:.2f}, gap {gap:.2f}, r {r_in:.2f}-{r_out:.2f} -> {ok}")
    return ok


if __name__ == "__main__":
    g = digits.build()
    best = None
    for k in np.arange(0.95, 0.5, -0.01):
        if check(k, g):
            best = k
            break
    for k in (best + 0.01, best):
        check(k, g, verbose=True)


def check2(k, R, g, M_in=M_IN, M_out=M_OUT, verbose=False, ten=None):
    """Window size free: smallest circle holding every glyph with M_in; neighbours must clear by M_out."""
    gl = place(glyph_list(k, g, ten), R)
    c = Point(0, R)
    need = 0
    for i in range(10):
        q = affinity.rotate(gl[i], 36 * i, origin=(0, 0))
        pts = np.array([p for poly in getattr(q, "geoms", [q]) for p in poly.exterior.coords])
        need = max(need, np.max(np.hypot(pts[:, 0], pts[:, 1] - R)))
    wd = 2 * (need + M_in)
    w = c.buffer(wd / 2, 256)
    m_out, gap, r_in, r_out = 1e9, 1e9, 1e9, 0
    for i in range(10):
        wi = affinity.rotate(w, -36 * i, origin=(0, 0))
        for j in (i - 1, (i + 1) % 10):
            m_out = min(m_out, wi.distance(gl[j]))
        gap = min(gap, gl[i].distance(gl[(i + 1) % 10]))
        pts = np.array([p for poly in getattr(gl[i], "geoms", [gl[i]]) for p in poly.exterior.coords])
        rr = np.hypot(pts[:, 0], pts[:, 1])
        r_in, r_out = min(r_in, rr.min()), max(r_out, rr.max())
    ok = m_out >= M_out and r_in >= DIMPLE_R + DIMPLE_D / 2 + 2.6 and r_out <= 30.0 and R + wd / 2 <= 32.3
    if verbose:
        print(f"k {k:.2f} (digit h {14.2*k:.1f}) R {R:.1f}: window D {wd:.1f}, out {m_out:.2f}, gap {gap:.2f}, r {r_in:.1f}-{r_out:.1f}, win outer {R+wd/2:.1f} -> {ok}")
    return ok, wd


def search(g, gap, sx=1.0, s=1.0):
    ten = make_ten(g, gap, sx, s)
    for k in np.arange(0.90, 0.40, -0.005):
        for R in np.arange(22.0, 27.01, 0.1):
            ok, wd = check2(k, R, g, ten=ten)
            if ok:
                return round(float(k), 3), round(float(R), 2), round(float(wd), 2)
