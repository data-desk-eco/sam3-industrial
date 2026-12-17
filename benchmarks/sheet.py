#!/usr/bin/env -S uv run -q --script
# /// script
# dependencies = ["numpy", "pillow", "requests", "duckdb", "pyproj", "scipy"]
# ///
import io, os, sys
B = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, B + '/../engine')
import duckdb, numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from scipy import ndimage
import esri

out, S, K = sys.argv[1], sys.argv[2], sys.argv[3]
M = (('e3500', (0, 255, 255)), ('sam2.1', (255, 140, 0)))
P, T = 360, 'data/tiles'
F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 13)
q = lambda s: duckdb.sql(s).fetchall()


def get(z, x, y):
    f = f'{T}/{z}/{x}/{y}'
    if os.path.exists(f): return open(f, 'rb').read()
    if b := esri.esri(z, x, y):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(b)
    return b


def back(w, r0, c0, n):
    ll = Transformer.from_crs(w[0], 4326, always_xy=True).transform
    C = [ll(w[1] + 10 * c, w[2] - 10 * r) for r, c in (
        (r0, c0), (r0 + n, c0), (r0 + n, c0 + n), (r0, c0 + n))]
    z = 17
    while max(abs(esri.gpx(*C[0], z)[0] - esri.gpx(*C[2], z)[0]),
              abs(esri.gpx(*C[0], z)[1] - esri.gpx(*C[2], z)[1])) > 2 * P:
        z -= 1
    G = [esri.gpx(*c, z) for c in C]
    x0, y0 = (int(min(g[i] for g in G)) // 256 for i in (0, 1))
    x1, y1 = (int(max(g[i] for g in G)) // 256 for i in (0, 1))
    im = Image.new('RGB', ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            try: im.paste(esri.image(get, z, x, y),
                          ((x - x0) * 256, (y - y0) * 256))
            except OSError: pass
    return im.transform((P, P), Image.QUAD, [
        v for g in G for v in (g[0] - x0 * 256, g[1] - y0 * 256)],
        Image.BICUBIC)


def edge(a, m, c):
    m = np.kron(m, np.ones((P // len(m) + 1,) * 2, bool))
    i = (np.arange(P) * len(m) / P).astype(int)
    m = m[np.ix_(i, i)]
    a[ndimage.binary_dilation(m ^ ndimage.binary_erosion(m), iterations=1)] = c


R = q(f"""select area, site, any_value(kind), any_value(hectares),
    list(struct_pack(model, iou)) from '{B}/sites.csv' where "set" = '{S}'
    and prompts = '{K}' group by all order by area, site""")
n = int(np.ceil(len(R) / 6))
sheet = Image.new('RGB', (6 * P, n * (P + 18)), 'white')
D = ImageDraw.Draw(sheet)
for k, (a, s, kind, ha, I) in enumerate(R):
    w = q(f"select crs, x0, ytop, wx, wy from '{B}/windows.csv' "
          f"where name = '{a}'")[0]
    W, H = int(w[3]), int(w[4])
    t = np.zeros(H * W, bool)
    t[[p for p, in q(f"select p from '{B}/ref/px.parquet' where area = '{a}' "
                     f"and i = {s}")]] = 1
    t = t.reshape(H, W)
    J = q(f"select j, r, c from '{B}/ref/{K}.parquet' where area = '{a}' "
          f"and site = {s}")
    m = {l: np.zeros((H, W), bool) for l, _ in M}
    for l, _ in M:
        for y, x, b in q(f"""select y, x, b from
                '{B}/pred/runs/{l}-{K}.parquet' where area = '{a}'
                and j in ({','.join(str(j[0]) for j in J)})"""):
            m[l][y, x:b] = 1
    u = t | m['e3500'] | m['sam2.1']
    r, c = (np.flatnonzero(u.any(i)) for i in (1, 0))
    n = int(max(r[-1] - r[0], c[-1] - c[0]) * 1.3) + 20
    r0, c0 = (r[0] + r[-1] - n) // 2, (c[0] + c[-1] - n) // 2
    g = np.array(back(w, r0, c0, n)) * .8

    def win(x):
        o = np.zeros((n, n), bool)
        a0, b0 = max(r0, 0), max(c0, 0)
        v = x[a0:r0 + n, b0:c0 + n]
        o[a0 - r0:a0 - r0 + len(v), b0 - c0:b0 - c0 + v.shape[1]] = v
        return o

    edge(g, win(t), (255, 255, 255))
    for l, col in M[::-1]:
        edge(g, win(m[l]), col)
    im = Image.fromarray(g.astype('uint8'))
    for _, y, x in J:
        y, x = ((v - o + .5) * P / n for v, o in ((y, r0), (x, c0)))
        ImageDraw.Draw(im).ellipse((x - 3, y - 3, x + 3, y + 3), 'yellow')
    x, y = k % 6 * P, k // 6 * (P + 18)
    sheet.paste(im, (x, y + 18))
    I = {i['model']: i['iou'] for i in I}
    D.text((x + 3, y + 2), f"{a} {kind.replace('_', ' ')}, {ha:.0f} ha: "
           f"{I['e3500']:.2f} / {I['sam2.1']:.2f}", 'black', F)
sheet.save(out, quality=88)
