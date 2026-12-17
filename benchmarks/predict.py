#!/usr/bin/env -S uv run -q --script
# /// script
# dependencies = ["numpy", "torch", "transformers", "pillow", "requests",
#   "shapely", "rasterio", "duckdb", "pyproj", "safetensors"]
# ///
import csv, os, sys
B = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [B, B + '/../engine']
import duckdb, numpy as np, shapely, torch
from pyproj import Transformer
from rasterio import Affine, features
import esri

E = os.environ.get
T, K, L = E('TILES', 'data/tiles'), E('PROMPTS', 'sources'), sys.argv[1]
D = ('cuda' if torch.cuda.is_available() else 'mps'
     if torch.backends.mps.is_available() else 'cpu')
A = {r['name']: r for r in csv.DictReader(open(B + '/windows.csv'))}


def get(z, x, y):
    f = f'{T}/{z}/{x}/{y}'
    if os.path.exists(f):
        return open(f, 'rb').read()
    if b := esri.esri(z, x, y):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(b)
    return b


if E('SAM2'):
    import sam2
    M = sam2.load(E('SAM2')).to(D)
    ask = lambda lat, lon: sam2.outline(M, lat, lon, get)
elif L != 'fetch':
    import model, outline
    M = model.load(E('SAM')).to(D).eval()
    ask = lambda lat, lon: outline.outline(
        M, lat, lon, get, float(E('MIN', 0)))[:2]
os.makedirs(f'data/pred/{L}', exist_ok=True)
for n in sys.argv[2:]:
    w, o = A[n], f'data/pred/{L}/{K}-{n}'
    x0, y0, W, H = (int(float(w[k])) for k in ('x0', 'ytop', 'wx', 'wy'))
    ll = Transformer.from_crs(w['crs'], 4326, always_xy=True).transform
    xy = Transformer.from_crs(4326, w['crs'], always_xy=True).transform
    S = duckdb.sql(f"select j, r, c from '{B}/ref/{K}.parquet' "
                   f"where area = '{n}' order by j").fetchall()
    R = {}
    for j, r, c in S:
        lon, lat = ll(x0 + 10 * c + 5, y0 - 10 * r - 5)
        if L == 'fetch':
            for k in range(3):
                try: esri.chip(lat, lon, -k, get)
                except OSError as e: print(e)
            continue
        try: g, s = ask(lat, lon)
        except OSError: g, s = None, 0
        m = np.zeros((H, W), bool)
        if g:
            g = shapely.transform(g, lambda p: np.column_stack(xy(*p.T)))
            m = features.rasterize([g], (H, W), transform=Affine(
                10, 0, x0, 0, -10, y0), dtype='uint8') > 0
        R[j] = float(s), m
    if L == 'fetch':
        continue
    g = {j: j for j, *_ in S}

    def root(j):
        while g[j] != j:
            j = g[j]
        return j

    for j, r, c in S:
        for k, y, x in S:
            if k < j and R[j][1][y, x] and R[k][1][r, c]:
                g[root(j)] = root(k)
    with open(o + '.csv', 'w') as f:
        v = csv.writer(f)
        v.writerow(('j', 'r', 'c', 'plant', 'score', 'contains'))
        v.writerows((j, r, c, root(j), round(R[j][0], 4), int(R[j][1][r, c]))
                    for j, r, c in S)
    with open(o + '-runs.csv', 'w') as f:
        v = csv.writer(f)
        v.writerow(('j', 'y', 'x', 'b'))
        for j, *_ in S:
            m = np.pad(R[j][1], ((0, 0), (1, 1)))
            y, x = np.nonzero(m[:, 1:] != m[:, :-1])
            v.writerows((j, a, b, c)
                        for a, b, c in zip(y[::2], x[::2], x[1::2]))
    print(n, len(S), flush=True)
