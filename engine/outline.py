#!/usr/bin/env -S uv run -q --script
# /// script
# dependencies = ["numpy", "torch", "transformers", "pillow", "requests",
#   "shapely", "rasterio"]
# ///
import csv, datetime, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from rasterio import Affine, features

N, MODEL = 1024, 'sam3-industrial-0.1.0'


def ha(g):
    return g.area * 111320 ** 2 * math.cos(math.radians(g.centroid.y)) / 1e4


def shape(m, s, inv, least=.17):
    ps = []
    if s >= least and m.any():
        r, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        b = m[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
        ps = [shapely.Polygon(shapely.geometry.shape(g).exterior) for g, _ in
              features.shapes(b.astype('uint8'), b,
                              transform=Affine.translation(c[0], r[0]))]
    if not ps: return
    c = shapely.Point(N / 2, N / 2)
    p = min(ps, key=lambda p: (p.distance(c), -p.area)).simplify(1)
    p = shapely.transform(p, lambda a: np.array([inv(*v) for v in a]))
    p = p.simplify(10 / 111320)
    return p if ha(p) >= .1 else None


def cached(z, x, y, T=os.environ.get('TILES')):
    import esri
    if not T: return esri.esri(z, x, y)
    f = f'{T}/{z}/{x}/{y}'
    if os.path.exists(f): return open(f, 'rb').read()
    if b := esri.esri(z, x, y):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(t := f'{f}.{os.getpid()}', 'wb').write(b)
        os.replace(t, f)
    return b


def outline(M, lat, lon, get=cached, least=.17):
    import esri, model
    k, m, s, (_, inv) = model.zoom(M, lambda k: esri.chip(lat, lon, -k, get))
    g = shape(m, float(s), inv, least)
    return g, float(s), k, bool(model.edge(m) >= .02)


def feature(M, r):
    lat, lon = float(r['lat']), float(r['lon'])
    try: g, s, k, e = outline(M, lat, lon)
    except OSError: g, s, k, e = None, 0, 0, False
    return dict(type='Feature', geometry=g and shapely.geometry.mapping(g),
                properties=r | dict(
                    outcome='clipped' if g and e else 'candidate' if g
                    else 'abstained', score=round(s, 3), level=k,
                    hectares=g and round(ha(g), 1), model=MODEL,
                    drawn=str(datetime.date.today())))


if __name__ == '__main__':
    import esri, model, torch
    a, w = sys.argv[1:], os.environ.get('WEIGHTS', os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    R = list(csv.DictReader(open(a[0]))) if len(a) == 1 else [
        dict(lat=a[0], lon=a[1])]
    M = None if os.environ.get('FETCH') else model.load(w).to(
        'cuda' if torch.cuda.is_available() else 'mps'
        if torch.backends.mps.is_available() else 'cpu').eval()
    if M is None:
        for r in R:
            for k in range(3):
                try: esri.chip(float(r['lat']), float(r['lon']), -k, cached)
                except OSError as e: print(e, file=sys.stderr)
        sys.exit()
    print('{"type": "FeatureCollection", "features": [')
    try:
        for j, r in enumerate(R):
            print(',' * (j > 0) + json.dumps(feature(M, r)), flush=True)
    except KeyboardInterrupt: pass
    print(']}')
