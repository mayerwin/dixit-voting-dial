"""Rank fonts by how well their digits 1-7 match the original dial's glyphs (IoU of rasters).

python font_match.py <font files or dirs...>
Each digit is normalised to the same height (and centred on its bbox); the score is the mean
IoU over the 7 digits, plus the mean aspect-ratio error.
"""
import sys, os, glob, pickle, numpy as np
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import Polygon
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

N = 96


def raster(geom):
    minx, miny, maxx, maxy = geom.bounds
    h = maxy - miny
    s = (N - 8) / h
    img = Image.new("L", (N * 2, N), 0)
    d = ImageDraw.Draw(img)
    cx = (minx + maxx) / 2
    for poly in getattr(geom, "geoms", [geom]):
        tr = lambda c: [((x - cx) * s + N, N - 4 - (y - miny) * s) for x, y in c]
        d.polygon(tr(poly.exterior.coords), fill=255)
        for i in poly.interiors:
            d.polygon(tr(i.coords), fill=0)
    return np.array(img) > 127, (maxx - minx) / h


def ref_glyphs():
    G = [p for p in pickle.load(open("glyphs_orig.pkl", "rb")) if p.area > 20]
    G = sorted(G, key=lambda p: ((np.degrees(np.arctan2(p.centroid.x, p.centroid.y)) + 30) % 360))
    out = []
    for p in G:
        a = np.degrees(np.arctan2(p.centroid.x, p.centroid.y))
        out.append(affinity.rotate(p, a, origin=(0, 0)))
    return out


def text_geom(ch, fname):
    tp = TextPath((0, 0), ch, size=100, prop=FontProperties(fname=fname))
    polys = [Polygon(v) for v in tp.to_polygons() if len(v) >= 3]
    g = Polygon()
    for p in polys:
        g = g.symmetric_difference(p.buffer(0))
    return g


REFG = ref_glyphs()
# small rotation search: the designer may have set each glyph a few degrees off radial
REFS = [[raster(affinity.rotate(g, d, origin="centroid")) for d in range(-8, 9, 2)] for g in REFG]
REF = [r[4] for r in REFS]


def score(fname):
    ious, ars = [], []
    for k, rots in enumerate(REFS):
        g = text_geom(str(k + 1), fname)
        if g.is_empty:
            return None
        m, ar = raster(g)
        best = max(rots, key=lambda r: (r[0] & m).sum() / max((r[0] | m).sum(), 1))
        ious.append((best[0] & m).sum() / max((best[0] | m).sum(), 1))
        ars.append(abs(ar - best[1]) / best[1])
    return float(np.mean(ious)), float(np.mean(ars)), ious


if __name__ == "__main__":
    files = []
    for a in sys.argv[1:]:
        files += [f for ext in ("ttf", "otf", "TTF", "OTF") for f in glob.glob(os.path.join(a, f"**/*.{ext}"), recursive=True)] if os.path.isdir(a) else [a]
    res = []
    for f in sorted(set(files)):
        try:
            s = score(f)
        except Exception as e:
            continue
        if s:
            res.append((s[0], s[1], f, s[2]))
    res.sort(reverse=True)
    for iou, ar, f, ious in res[:25]:
        print(f"{iou:.3f}  ar_err {ar:.3f}  {os.path.basename(f)}  {' '.join(f'{x:.2f}' for x in ious)}")
