import csv
import numpy as np, shapely
from PIL import Image, ImageDraw
from cut import draw, E, gpx

Image.MAX_IMAGE_PIXELS = None
csv.field_size_limit(1 << 30)
S = {r['id']: r for r in csv.DictReader(open(f'{E}/sites-v5.csv'))}
G = {r['id']: shapely.from_wkt(r['wkt'])
     for r in csv.DictReader(open(f'{E}/geom-v5.csv'))}
W = {r['id']: r['win'] for r in csv.DictReader(open(f'{E}/dev.csv'))}
C = {(r['id'], int(r['k'])): r
     for r in csv.DictReader(open(f'{E}/chips-v5.csv'))}
T = shapely.STRtree(list(G.values()))
K = list(G)
g = np.random.default_rng(11)
dev = sorted(i for i in S if S[i]['tier'] == 'dev')
pick = g.choice(dev, 16, replace=False)


def view(i):
    nb = [G[K[j]] for j in T.query(G[i].buffer(.005)) if K[j] != i]
    u = shapely.union_all([G[i], *nb])
    for k in range(3):
        c = C[i, k]
        z, x0, y0 = int(c['z']), int(c['x0']), int(c['y0'])
        a, b, cc, d = u.bounds
        (x1, y1), (x2, y2) = gpx(a, d, z), gpx(cc, b, z)
        if max(x2 - x1, y2 - y1) < 1000 or k == 2: break
    cx, cy = round((x1 + x2) / 2) - x0, round((y1 + y2) / 2) - y0
    im = Image.new('RGB', (1024, 1024))
    im.paste(Image.open(f'{E}/m/{i}.{k}.jpg').crop(
        (cx - 512, cy - 512, cx + 512, cy + 512)))
    a = np.asarray(im).copy()
    o = (x0 + cx - 512, y0 + cy - 512, 1024, 1024)
    for q, col in ((shapely.union_all(nb), (0, 255, 255)),
                   (G[i], (255, 255, 0))):
        n = np.asarray(draw([q], z, *o))
        a[(n != np.roll(n, 3, 0)) | (n != np.roll(n, 3, 1))] = col
    im = Image.fromarray(a).resize((320, 320), Image.LANCZOS)
    s = S[i]
    ImageDraw.Draw(im).text((4, 4), f"{i} {s['kind']} {s['hectares']} ha k{k}"
                            f"\n{W[i]} {s['split']} nb={len(nb)}",
                            (255, 255, 255), stroke_width=2,
                            stroke_fill=(0, 0, 0))
    return im


s = Image.new('RGB', (1280, 1280))
for n, i in enumerate(pick):
    s.paste(view(i), (n % 4 * 320, n // 4 * 320))
s.save(f'{E}/qa/11.jpg', quality=88)
