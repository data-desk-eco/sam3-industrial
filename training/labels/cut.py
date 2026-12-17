import csv, math, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, shapely
from PIL import Image, ImageDraw
from sheet import E, gpx, mosaic, rd

P, M, L = 560, 2.4, os.environ.get('LEVELS')


def draw(gs, z, x0, y0, w, h):
    im = Image.new('L', (w, h))
    D = ImageDraw.Draw(im)
    r = lambda e: [tuple(np.subtract(gpx(*p, z), (x0, y0))) for p in e.coords]
    for g in gs:
        for q in shapely.get_parts(g):
            if q.geom_type != 'Polygon': continue
            D.polygon(r(q.exterior), 1)
            for e in q.interiors: D.polygon(r(e), 0)
    return im


def site(f, F, N, only=False):
    i, g = f['id'], shapely.from_wkt(f['wkt'])
    c = g.centroid
    z0 = round(math.log2(156543.03 * math.cos(math.radians(c.y)) / M))
    pts = [(float(r['lon']), float(r['lat'])) for r in F[i]]
    a, b, cc, d = shapely.union_all([g, *map(shapely.Point, pts)]).bounds
    out, B = [], shapely.box(a - .1, b - .06, cc + .1, d + .06)
    for k in range(3):
        z = z0 - k
        (x1, y1), (x2, y2) = gpx(a, d, z), gpx(cc, b, z)
        x0, y0 = math.floor(x1) - P, math.floor(y1) - P
        w, h = math.ceil(x2) + P - x0, math.ceil(y2) + P - y0
        if only:
            out += [(z, x, y) for x in range(x0 // 256, (x0 + w) // 256 + 1)
                    for y in range(y0 // 256, (y0 + h) // 256 + 1)]
        else:
            p = f'{E}/m/{i}.{k}'
            if not os.path.exists(p + '.jpg'):
                q = draw([g], z, x0, y0, w, h)
                q.save(p + '.png')
                o = draw([shapely.from_wkt(r['wkt']) for r in N[i]] +
                         [v for u, v in A.items() if u != i and
                          v.intersects(B)], z, x0, y0, w, h)
                o.paste(0, mask=q.point(lambda v: v * 255))
                o.save(p + '.others.png')
                mosaic(z, x0, y0, w, h).save(p + '.jpg', quality=92)
            m = 156543.03 * math.cos(math.radians(c.y)) / 2 ** z
            out.append((i, k, z, x0, y0, w, h, round(m, 3), ''))
        e, s, n, t = g.bounds
        if max(np.subtract(gpx(n, s, z), gpx(e, t, z))) <= 500 and not L:
            break
    return out


if __name__ == '__main__':
    os.makedirs(f'{E}/m', exist_ok=True)
    S = {r['id'] for r in csv.DictReader(open(os.environ.get(
        'IDS', f'{E}/sites.csv')))}
    ok = S if 'IDS' in os.environ else {r['id'] for r in csv.DictReader(
        open(f'{E}/verdicts.csv')) if r['pass'] == '1'}
    fac = sorted((f for f in csv.DictReader(open(os.environ.get(
                      'FAC', f'{E}/fac.csv')))
                  if f['id'] in ok and (not L or f['id'] in S)
                  and (f['tier'] in sys.argv[2:] or not sys.argv[2:])),
                 key=lambda f: int(f['pr'] or 0))
    F = rd(os.environ.get('FL', f'{E}/flares.csv'))
    N = rd(os.environ.get('NEAR', f'{E}/near.csv'))
    A = {f['id']: shapely.from_wkt(f['wkt']) for f in fac}
    if sys.argv[1] == 'tiles':
        from sheet import get
        T = sorted({t for f in fac for t in site(f, F, N, True)})
        print(len(T), 'tiles', flush=True)
        with ThreadPoolExecutor(48) as x:
            for j, _ in enumerate(x.map(lambda t: get(*t), T)):
                if j % 5000 == 0: print(j, flush=True)
    else:
        with ThreadPoolExecutor(16) as x, \
                open(f'{E}/' + (L or 'chips.csv'), 'w') as o:
            w = csv.writer(o)
            w.writerow(('id', 'k', 'z', 'x0', 'y0', 'w', 'h', 'mpp', 'date'))
            for r in x.map(lambda f: site(f, F, N), fac): w.writerows(r)
