"""Inspect the original Dixit dial parts: bounds, flat z levels, top/bottom heightmaps."""
import trimesh, numpy as np
from PIL import Image

for f in ["shapr3d_export_2025-06-22_16h52m_id2", "dixit_id16", "dixit_id18"]:
    m = trimesh.load(f"../original/stl/{f}.stl")
    print(f, m.bounds.round(2).tolist(), "wt", m.is_watertight, "vol", round(m.volume, 1))
    n = m.face_normals
    up = np.abs(n[:, 2]) > 0.99
    zs = np.round(m.triangles_center[up][:, 2], 2)
    lv = {}
    for z, s, ar in zip(zs, np.sign(n[up][:, 2]), m.area_faces[up]):
        lv[(z, int(s))] = lv.get((z, int(s)), 0) + ar
    for k in sorted(lv):
        if lv[k] > 1:
            print("  z", k, round(lv[k], 1))
    res = 0.1
    xs = np.arange(m.bounds[0, 0], m.bounds[1, 0], res)
    ys = np.arange(m.bounds[0, 1], m.bounds[1, 1], res)
    X, Y = np.meshgrid(xs, ys)
    o = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
    for name, zdir, z0 in [("top", -1, m.bounds[1, 2] + 1), ("bot", 1, m.bounds[0, 2] - 1)]:
        o[:, 2] = z0
        loc, ri, _ = m.ray.intersects_location(o, np.tile([0, 0, zdir], (len(o), 1)), multiple_hits=False)
        H = np.full(X.size, np.nan)
        H[ri] = loc[:, 2]
        H = H.reshape(X.shape)[::-1]
        lo, hi = np.nanmin(H), np.nanmax(H)
        img = np.where(np.isnan(H), 0, 40 + 215 * (H - lo) / (hi - lo + 1e-9)).astype(np.uint8)
        Image.fromarray(img).save(f"hm_{f[:8]}_{name}.png")
        np.save(f"hm_{f[:8]}_{name}.npy", H)
        print("  ", name, "range", round(lo, 2), round(hi, 2), "origin", m.bounds[0, :2].round(2))
