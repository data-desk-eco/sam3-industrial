import csv
import numpy as np, shapely
from PIL import Image, ImageDraw
from cut import draw, E, gpx

Image.MAX_IMAGE_PIXELS = None
S = {r['id']: r for r in csv.DictReader(open(f'{E}/sites-v3.csv'))}
G = {f['id']: shapely.from_wkt(f['wkt'])
     for f in csv.DictReader(open(f'{E}/fac.csv')) if f['id'] in S}
C = {(r['id'], int(r['k'])): r
     for r in csv.DictReader(open(f'{E}/chips-v3.csv'))}
g = np.random.default_rng(9)
new = [i for i in S if S[i]['tier'] == 'new3']
P = []
for i in g.permutation(new):
    for j in S:
        if j != i and G[i].distance(G[j]) < .004:
            P.append((i, j)); break
    if len(P) == 12: break


def view(i, j):
    u = shapely.union_all([G[i], G[j]])
    for k in range(3):
        c = C.get((i, k))
        if not c: continue
        z, x0, y0, w, h = (int(c[v]) for v in ('z', 'x0', 'y0', 'w', 'h'))
        a, b, cc, d = u.bounds
        (x1, y1), (x2, y2) = gpx(a, d, z), gpx(cc, b, z)
        if max(x2 - x1, y2 - y1) < 1000 or k == 2: break
    cx, cy = round((x1 + x2) / 2) - x0, round((y1 + y2) / 2) - y0
    im = Image.new('RGB', (1024, 1024))
    im.paste(Image.open(f'{E}/m/{i}.{k}.jpg').crop(
        (cx - 512, cy - 512, cx + 512, cy + 512)))
    a = np.asarray(im).copy()
    for q, col in ((G[j], (0, 255, 255)), (G[i], (255, 255, 0))):
        m = np.asarray(draw([q], z, x0 + cx - 512, y0 + cy - 512, 1024,
                            1024))
        a[(m != np.roll(m, 3, 0)) | (m != np.roll(m, 3, 1))] = col
    im = Image.fromarray(a).resize((320, 320), Image.LANCZOS)
    ImageDraw.Draw(im).text((4, 4), f"{i} {S[i]['kind']} {S[i]['hectares']}"
                            f" ha k{k}\n{j} {S[j]['kind']} {S[j]['hectares']}"
                            " ha", (255, 255, 255), stroke_width=2,
                            stroke_fill=(0, 0, 0))
    return im


s = Image.new('RGB', (1280, 960))
for n, (i, j) in enumerate(P):
    s.paste(view(i, j), (n % 4 * 320, n // 4 * 320))
s.save(f'{E}/qa/09.jpg', quality=88)
