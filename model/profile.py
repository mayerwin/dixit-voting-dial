"""Radial cross-sections (plane through the axis, along +y) of cap, disc and base, to read the stack-up."""
import numpy as np, trimesh
import manifold3d as mf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sections import to_manifold, cs_to_shapely


def radial(stl, axis_x, name, ax, color, z_flip=None, dz=0.0):
    m = trimesh.load(stl)
    m.apply_translation([-axis_x, 0, 0])
    M = to_manifold(m)
    # plane x = 0 -> rotate so that x becomes z, then slice at 0
    R = M.rotate((0, 90, 0))           # x -> -z
    s = cs_to_shapely(R.slice(0.0))
    # in rotated coords: new x = -old z ... map back: (u, v) = (old z, old y)
    from shapely import affinity
    s = affinity.affine_transform(s, [0, 1, 1, 0, 0, 0])  # swap -> (y, z')
    b = s.bounds
    print(name, "section bounds", np.round(b, 2))
    for p in getattr(s, "geoms", [s]):
        x, y = p.exterior.xy
        y = np.array(y)
        if z_flip is not None:
            y = z_flip - y
        ax.fill(x, np.array(y) + dz, color=color, alpha=0.6, ec="k", lw=0.4)
    return s


if __name__ == "__main__":
    fig, axs = plt.subplots(3, 1, figsize=(14, 9))
    for ax, (f, axx, c) in zip(axs, [("out/cap10.stl", 0.0, "gold"), ("out/disc10_body.stl", 0.0, "lightgrey"), ("out/base.stl", 2.87, "grey")]):
        radial(f, axx, f, ax, c)
        ax.set_aspect("equal"); ax.grid(True, lw=0.3)
        ax.set_xticks(np.arange(-40, 41, 2)); ax.tick_params(labelsize=6)
    fig.savefig("profiles.png", dpi=110, bbox_inches="tight")
