import csv, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, 'training')
from mosaic import O, rows, sites, mask, jpg, cut

T, C = 320, 4


def view(i, k, y, x, t):
    a = cut(jpg(i, k), y, x).copy()
    for m, c in ((cut(mask(i, k, '.others'), y, x), (0, 255, 255)),
                 (cut(mask(i, k), y, x), (255, 255, 0))):
        e = (m != np.roll(m, 2, 0)) | (m != np.roll(m, 2, 1))
        a[e] = c
    a[505:519, 510:514] = a[510:514, 505:519] = (255, 0, 0)
    im = Image.fromarray(a).resize((T, T), Image.LANCZOS)
    s = sites[i]
    ImageDraw.Draw(im).text((4, 4), f"{i} {s['kind']} {s['hectares']} ha "
                            f"k{k}\n{t}", (255, 255, 255), stroke_width=2,
                            stroke_fill=(0, 0, 0))
    return im


def sheet(n, V):
    s = Image.new('RGB', (C * T, -(-len(V) // C) * T))
    for j, v in enumerate(V):
        s.paste(view(*v), (j % C * T, j // C * T))
    s.save(f'{O}/qa/{n:02d}.jpg', quality=88)


def mid(i, k):
    ys, xs = np.nonzero(mask(i, k))
    p = [r for r in P if r['id'] == i and int(r['k']) == k]
    return (int(p[0]['y']), int(p[0]['x']), p[0]['source']) if p else \
        (int(ys.mean()), int(xs.mean()), 'centre')


P = rows('points')
g = np.random.default_rng(7)
if os.environ.get('SMALL'):
    sm = g.choice(sorted(i for i, s in sites.items()
                         if float(s['hectares']) < 50), 12, replace=False)
    sheet(8, [(i, k, *mid(i, k)) for i in sm for k in (1, 2)])
    raise SystemExit
S = [(r['id'], int(r['k']), int(r['y']), int(r['x']),
      f"{r['kind']} ext={r['exterior']}") for r in rows('qa/samples')]
for j in range(0, 40, 12): sheet(j // 12 + 1, S[j:j + 12])
big = sorted(sites, key=lambda i: -float(sites[i]['hectares']))[:12]
ch = {(r['id'], int(r['k'])) for r in rows('chips')}


sheet(5, [(i, k, *mid(i, k)) for i in big
          for k in [max(k for j, k in ch if j == i)]])
X = [r for r in P if r['exterior'] == '1' and r['k'] == '0']
sheet(6, [(r['id'], 0, int(r['y']), int(r['x']), r['source'] + ' ext=1')
          for r in (X[j] for j in g.choice(len(X), 12, replace=False))])
nb = [i for i in sites if int(sites[i]['neighbours']) > 0]
sheet(7, [(i, 0, *mid(i, 0)) for i in g.choice(nb, 12, replace=False)])
