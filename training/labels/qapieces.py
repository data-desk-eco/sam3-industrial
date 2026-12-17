import csv, sys
import numpy as np, shapely
from PIL import Image, ImageDraw
from cut import draw, E, gpx

Image.MAX_IMAGE_PIXELS = None
csv.field_size_limit(1 << 30)
T = sys.argv[1]
S = {r['id'] for r in csv.DictReader(open(f'{E}/sites-v5.csv'))
     if r['tier'] == T}
P = {r['id']: r for r in csv.DictReader(open(
    f"{E}/{'prop' if T == 'prop' else 'pieces'}.csv"))}
C = {(r['id'], int(r['k'])): r for f in ((
    'chips-prop',) if T == 'prop' else ('chips-split', 'chips-split2'))
     for r in csv.DictReader(open(f'{E}/{f}.csv'))}
from collections import Counter
g = np.random.default_rng(12 if T == 'prop' else 10)
n = Counter(P[i]['parent'] for i in S)
Z = sorted(i for i in S if n[P[i]['parent']] >= 2)
pick = g.choice(Z, min(16, len(Z)), replace=False)


def view(i):
    f = P[i]
    G = shapely.from_wkt(f['wkt'])
    sib = [shapely.from_wkt(r['wkt']) for r in P.values() if r['id'] in S
           and r['parent'] == f['parent'] and r['id'] != i]
    u = shapely.union_all([G, *sib])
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
    a = np.asarray(im).astype(float)
    o = (x0 + cx - 512, y0 + cy - 512, 1024, 1024)
    m = np.asarray(draw([G], z, *o)) > 0
    a[m] = a[m] * .55 + np.array([255, 255, 0]) * .45
    for q, col in ((shapely.union_all(sib), (0, 255, 255)),
                   (shapely.from_wkt(f['pwkt']), (255, 255, 255))):
        n = np.asarray(draw([q], z, *o))
        e = (n != np.roll(n, 3, 0)) | (n != np.roll(n, 3, 1))
        if col[0] == 255: e &= (np.indices(e.shape).sum(0) // 12) % 2 == 0
        a[e] = col
    im = Image.fromarray(a.astype('uint8')).resize((320, 320), Image.LANCZOS)
    ImageDraw.Draw(im).text((4, 4), f"{i} {f['kind']} {f['hectares']} ha "
                            f"k{k} {f.get('how') or f['n_prompts']}",
                            (255, 255, 255), stroke_width=2,
                            stroke_fill=(0, 0, 0))
    return im


s = Image.new('RGB', (1280, 1280))
for n, i in enumerate(pick):
    s.paste(view(i), (n % 4 * 320, n // 4 * 320))
s.save(f"{E}/qa/{12 if T == 'prop' else 10}.jpg", quality=88)
