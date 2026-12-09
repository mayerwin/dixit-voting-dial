"""Cut the original parts at several heights and plot the 2-D sections (shapely), to read the design."""
import sys, trimesh, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Polygon
from shapely.ops import unary_union


def to_manifold(m):
    import manifold3d as mf
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                               tri_verts=np.asarray(m.faces, np.uint32)))


def cs_to_shapely(cs):
    """CrossSection -> shapely via even-odd of all loops."""
    g = Polygon()
    for loop in cs.to_polygons():
        if len(loop) >= 3:
            g = g.symmetric_difference(Polygon(loop).buffer(0))
    return g


def section(m, z):
    return cs_to_shapely(to_manifold(m).slice(z))


def plot(geoms, fn, title=""):
    fig, ax = plt.subplots(figsize=(10, 10))
    for g, c in geoms:
        gs = g.geoms if hasattr(g, "geoms") else [g]
        for q in gs:
            if q.is_empty:
                continue
            x, y = q.exterior.xy
            ax.fill(x, y, color=c, alpha=0.5, lw=0.5, ec="k")
            for i in q.interiors:
                x, y = i.xy
                ax.fill(x, y, color="white", lw=0.5, ec="k")
    ax.set_aspect("equal"); ax.grid(True, lw=0.3); ax.set_title(title)
    fig.savefig(fn, dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    f = sys.argv[1]
    zs = [float(z) for z in sys.argv[2].split(",")]
    m = trimesh.load(f"../original/stl/{f}.stl")
    c = (m.bounds[0] + m.bounds[1]) / 2
    m.apply_translation([-c[0], -c[1], 0])
    print(f, "bounds centred", m.bounds.round(2).tolist())
    cols = ["tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple"]
    for i, z in enumerate(zs):
        g = section(m, z)
        print(f" z={z}: area {g.area:.1f}, bounds {np.round(g.bounds, 2)}")
        plot([(g, cols[i % 5])], f"sec_{f[-4:]}_{z}.png", f"{f} z={z}")
