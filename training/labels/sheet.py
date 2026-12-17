import csv, io, math, os, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import requests, shapely
from PIL import Image, ImageDraw
sys.path.insert(0, 'engine')
from esri import URL, gpx, grey

E, C = 'data', 'data/t'
J = os.environ.get('J', f'{E}/judge')
X, MN = (float(os.environ.get(k, v)) for k, v in (('X', 2), ('MN', 600)))
S = requests.Session()
S.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=64))
csv.field_size_limit(1 << 30)


def get(z, x, y):
    p = f'{C}/{z}/{x}/{y}.jpg'
    if os.path.exists(p): return open(p, 'rb').read()
    for i in range(5):
        try:
            r = S.get(URL.format(z, y, x), timeout=30)
            if r.ok and r.content:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                q = f'{p}.{id(r)}'
                open(q, 'wb').write(r.content)
                os.replace(q, p)
                return r.content
        except requests.RequestException: pass
        __import__('time').sleep(2 ** i)


def tile(z, x, y):
    im = Image.open(io.BytesIO(get(z, x, y))).convert('RGB')
    if z > 10 and grey(im):
        a, c = x % 2 * 128, y % 2 * 128
        im = tile(z - 1, x // 2, y // 2).crop((a, c, a + 128, c + 128))
        im = im.resize((256, 256), Image.LANCZOS)
    return im


def mosaic(z, x0, y0, w, h):
    im = Image.new('RGB', (w, h))
    for tx in range(x0 // 256, (x0 + w - 1) // 256 + 1):
        for ty in range(y0 // 256, (y0 + h - 1) // 256 + 1):
            im.paste(tile(z, tx, ty), (tx * 256 - x0, ty * 256 - y0))
    return im


def rd(f):
    d = defaultdict(list)
    for r in csv.DictReader(open(f)): d[r['id']].append(r)
    return d


def sheet(f, F, N):
    i, g = f['id'], shapely.from_wkt(f['wkt'])
    fl = sorted(F[i], key=lambda r: float(r['metres']))
    pts = [(float(r['lon']), float(r['lat'])) for r in fl]
    a, b, c, d = shapely.union_all([g, *map(shapely.Point, pts)]).bounds
    la = (b + d) / 2
    k = 111320 * math.cos(math.radians(la))
    s = max(max((c - a) * k, (d - b) * 111320) * X, MN)
    for z in range(12, 20):
        mpp = 156543.03 * math.cos(math.radians(la)) / 2 ** z
        if s / mpp >= 640 or z == 19: break
    n = round(s / mpp)
    cx, cy = gpx((a + c) / 2, la, z)
    x0, y0 = round(cx - n / 2), round(cy - n / 2)
    im = mosaic(z, x0, y0, n, n).resize((640, 640), Image.LANCZOS)
    r = 640 / n
    px = lambda p: tuple((u - v) * r for u, v in zip(gpx(*p, z), (x0, y0)))
    o = im.copy()
    D = ImageDraw.Draw(o)
    ring = lambda q: [px(p) for p in q.coords]
    for w in N[i]:
        for q in shapely.get_parts(shapely.from_wkt(w['wkt'])):
            if q.geom_type == 'Polygon':
                D.line(ring(q.exterior), (0, 255, 255), 1)
    for q in shapely.get_parts(shapely.from_wkt(f.get('pwkt') or
                                                'POLYGON EMPTY')):
        L = ring(q.exterior)
        for (x1, y1), (x2, y2) in zip(L, L[1:]):
            n = max(int(math.hypot(x2 - x1, y2 - y1) / 6), 1)
            for j in range(0, n, 2):
                D.line([(x1 + (x2 - x1) * j / n, y1 + (y2 - y1) * j / n),
                        (x1 + (x2 - x1) * (j + 1) / n,
                         y1 + (y2 - y1) * (j + 1) / n)], (255, 255, 255), 1)
    for q in shapely.get_parts(g):
        for e in [q.exterior, *q.interiors]:
            D.line(ring(e), (255, 255, 0), 2)
    for j, p in enumerate(pts, 1):
        x, y = px(p)
        D.ellipse((x - 7, y - 7, x + 7, y + 7), outline=(255, 0, 255), width=2)
        D.text((x + 9, y - 6), str(j), (255, 0, 255), stroke_width=2,
               stroke_fill=(0, 0, 0))
    m = mpp / r
    L = max(v for v in (50, 100, 200, 500, 1000, 2000, 5000) if v / m < 220)
    for t in (im, o):
        Q = ImageDraw.Draw(t)
        Q.rectangle((10, 618, 10 + L / m, 626), (255, 255, 255), (0, 0, 0))
        Q.text((14 + L / m, 612), f'{L} m', (255, 255, 255), stroke_width=2,
               stroke_fill=(0, 0, 0))
    s = Image.new('RGB', (1280, 640))
    s.paste(im); s.paste(o, (640, 0))
    s.save(f'{J}/{i}.jpg', quality=90)
    return [(i, j, r['detection']) for j, r in enumerate(fl, 1)]


if __name__ == '__main__':
    F = rd(os.environ.get('FL', f'{E}/flares.csv'))
    N = rd(os.environ.get('NEAR', f'{E}/near.csv'))
    I = rd(os.environ.get('IDS', f'{E}/fac.csv'))
    fac = [f for f in csv.DictReader(open(os.environ.get('FAC',
                                                          f'{E}/fac.csv')))
           if not os.path.exists(f"{J}/{f['id']}.jpg")
           and (f['id'] in F or 'ONLY' not in os.environ)
           and ('IDS' not in os.environ or f['id'] in I)]
    os.makedirs(J, exist_ok=True)
    new = not os.path.exists(f'{J}/flares.csv')
    with ThreadPoolExecutor(48) as x, open(f'{J}/flares.csv', 'a') as o:
        w = csv.writer(o)
        if new: w.writerow(('id', 'n', 'detection'))
        def go(f):
            try: return sheet(f, F, N)
            except Exception as e: print(f['id'], e, flush=True); return []
        for r in x.map(go, fac): w.writerows(r)
