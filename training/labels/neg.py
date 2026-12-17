import csv, math, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from sheet import gpx, mosaic

O, N, n = 'data/neg', 1280, int(os.environ.get('NEG', 1500))
Q = dict(town=.35, core=.10, farm=.20, bare=.15, forest=.10, coast=.08,
         water=.02)
g = np.random.default_rng(7)
C = list(csv.DictReader(open(f'{O}/cand.csv')))
z0 = lambda r: round(math.log2(156543.03 * math.cos(math.radians(float(
    r['lat']))) / 2.4))


def at(r, k, s):
    cx, cy = gpx(float(r['lon']), float(r['lat']), z0(r) - k)
    return mosaic(z0(r) - k, round(cx) - s // 2, round(cy) - s // 2, s, s)


def feat(r):
    a = np.asarray(at(r, 2, 320), np.float32) / 255
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    v = a.mean(2)
    t = np.abs(ndimage.laplace(ndimage.gaussian_filter(v, .7)))
    sd = ndimage.uniform_filter(v ** 2, 9) - ndimage.uniform_filter(v, 9) ** 2
    wa = (B > R + .01) & (sd < 2e-4) & (v < .4)
    ve = (G > R + .01) & (G > B + .01)
    return wa.mean(), ve.mean(), v[ve].mean() if ve.any() else 1, t.mean(), \
        v.mean(), (v > .9).mean()


def cls(f):
    wa, ve, dv, t, v, wh = f
    if wa > .85: return 'water'
    if wa > .1: return 'coast'
    if t > .05 and ve < .35: return 'core' if t > .075 else 'town'
    if t > .045: return 'town'
    if ve > .5 and dv < .22: return 'forest'
    if ve > .2: return 'farm'
    return 'bare'


def ok(a):
    v = a.mean(2) / 255
    b = ndimage.zoom(ndimage.zoom(v, .25, order=1), 4, order=1)
    return (v > .92).mean() < .2 and v.std() > .03 and np.abs(
        v - b).mean() > .012


def cut(j, r, c):
    i = f'NEG_{j:06d}'
    a = np.asarray(at(r, 0, N))
    if not ok(a): return None
    Image.fromarray(a).save(f'{O}/m/{i}.0.jpg', quality=92)
    z = Image.new('L', (N, N))
    z.save(f'{O}/m/{i}.0.png')
    z.save(f'{O}/m/{i}.0.others.png')
    cx, cy = gpx(float(r['lon']), float(r['lat']), z0(r))
    m = 156543.03 * math.cos(math.radians(float(r['lat']))) / 2 ** z0(r)
    return i, r, c, (i, 0, z0(r), round(cx) - N // 2, round(cy) - N // 2, N,
                     N, round(m, 3), '')


def pick(L, m, sp):
    L = [L[j] for j in g.permutation(len(L))]
    with ThreadPoolExecutor(48) as x:
        F = dict(zip((r['c'] for r in L), x.map(feat, L)))
    by = {}
    for r in L: by.setdefault(cls(F[r['c']]), []).append(r)
    print(sp, {k: len(v) for k, v in by.items()}, flush=True)
    out, used, A = [], [], {}
    for k, want in [*((k, round(q * m)) for k, q in Q.items()),
                    *((k, m) for k in ('town', 'farm', 'bare', 'forest'))]:
        want = min(want, m - len(out))
        for r in by.get(k, []):
            if want <= 0: break
            p = np.array([float(r['lon']), float(r['lat'])])
            if r['c'] in A or A.get(r['anchor'], 0) >= (
                    2 if sp == 'train' else 9) or any(np.hypot(*(p - u) * [
                    math.cos(math.radians(p[1])), 1]) < .02 for u in used):
                continue
            out.append((r, k))
            used.append(p)
            A[r['anchor']] = A.get(r['anchor'], 0) + 1
            A[r['c']] = 1
            want -= 1
    return out


if __name__ == '__main__':
    R, j, rows = [], 0, []
    for sp, m in (('val', n // 10), ('train', n)):
        P = pick([r for r in C if r['split'] == sp], int(m * 1.14), sp)
        with ThreadPoolExecutor(16) as x:
            for o in x.map(lambda e: cut(*e), [(j + 1 + q, r, c) for q, (
                    r, c) in enumerate(P)]):
                if o: rows.append((sp, o))
        j += len(P)
    w = {f: csv.writer(open(f'{O}/{f}.csv', 'w')) for f in
         ('sites', 'chips', 'points', 'class')}
    w['sites'].writerow(('id', 'kind', 'tier', 'hectares', 'lat', 'lon',
                         'region', 'split', 'group', 'neighbours', 'flares',
                         'w'))
    w['chips'].writerow(('id', 'k', 'z', 'x0', 'y0', 'w', 'h', 'mpp', 'date'))
    w['points'].writerow(('id', 'k', 'detection', 'y', 'x', 'exterior',
                          'fits', 'source'))
    w['class'].writerow(('id', 'class', 'anchor', 'split'))
    for sp, (i, r, c, ch) in rows:
        w['sites'].writerow((i, 'none', 'neg', 0, r['lat'], r['lon'],
                             r['region'], sp, i, 0, 0, 1))
        w['chips'].writerow(ch)
        w['points'].writerow((i, 0, 'none', N // 2, N // 2, 0, 1, 'none'))
        w['class'].writerow((i, c, r['anchor'], sp))
    print(len(rows), 'negatives')
