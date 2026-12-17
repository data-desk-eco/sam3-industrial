import csv, math, os, sys, time, zlib
sys.path.insert(0, 'engine')
import numpy as np, shapely, shapely.ops
from shapely import affinity
import esri, model
from outline import shape

E = os.environ.get
T, mode = E('TILES', 'data/tiles'), E('MODE', 'pieces')


def get(z, x, y):
    f = f'{T}/{z}/{x}/{y}'
    if os.path.exists(f):
        return open(f, 'rb').read()
    if b := esri.esri(z, x, y):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(b)
    return b


def frame(g):
    c = g.centroid
    k = 111320 * math.cos(math.radians(c.y))
    f = lambda g: affinity.affine_transform(
        g, [k, 0, 0, 110540, -k * c.x, -110540 * c.y])
    b = lambda g: affinity.affine_transform(
        g, [1 / k, 0, 0, 1 / 110540, c.x, c.y])
    return f, b


def points(g, n, rng):
    d = min(60, .1 * math.sqrt(g.area))
    i = g.buffer(-d) if g.buffer(-d).area > .2 * g.area else g
    s = math.sqrt(i.area / n)
    x0, y0, x1, y1 = i.bounds
    P = [shapely.Point(x + rng.uniform(-s, s) / 4, y + rng.uniform(-s, s) / 4)
         for x in np.arange(x0 + s / 2, x1, s)
         for y in np.arange(y0 + s / 2, y1, s)]
    P = [p for p in P if i.contains(p)] or [shapely.Point(
        shapely.ops.polylabel(i if i.geom_type == 'Polygon' else max(
            i.geoms, key=lambda g: g.area), 1))]
    return [P[j] for j in rng.permutation(len(P))[:n]]


def wet(a, y, x):
    a = np.asarray(a, np.float32)[max(y - 32, 0):y + 32, max(x - 32, 0):x + 32]
    r, g, b = a.reshape(-1, 3).mean(0)
    return a.mean(2).std() < float(E('TEX', 6)) or b > r + 15 and b > g


def ask(M, lon, lat):
    k, m, s, (a, inv) = model.zoom(M, lambda k: esri.chip(lat, lon, -k, get))
    y, x = (int(v.mean()) for v in np.nonzero(m)) if m.any() else (0, 0)
    c = len(m) // 2
    if not m[c, c] or m.mean() > .6 or model.edge(m) >= .02 or wet(a, y, x):
        return None, float(s), k
    return shape(m, 1, inv), float(s), k


def pieces(i, g, f, b, R):
    C = [(f(p).intersection(g), s, f(q)) for p, s, q in R if p and s >= .5]
    C = [c for c in C if not c[0].is_empty]
    ov = lambda a, b: a.intersection(b).area > .5 * min(a.area, b.area)
    iou = lambda a, b: a.intersection(b).area > .5 * a.union(b).area
    S = sorted([(p, s, [t for t, (r, _, q) in enumerate(C)
                        if p.contains(q) and iou(p, r)]) for p, s, _ in C],
               key=lambda c: (-len(c[2]), -c[0].area / c[0].length, -c[1]))
    u, o = shapely.Polygon(), []
    for p, s, v in S:
        if any(ov(p, q) for q, *_ in o):
            continue
        p = p.difference(u)
        if p.area >= 3e4:
            u = u.union(p)
            o.append((p, np.mean([C[t][1] for t in v] or [s]), len(v)))
    return [(f'{i}_p{j}', i, round(p.area / 1e4, 1), round(v, 3), n,
             b(p.simplify(10)).wkt) for j, (p, v, n) in enumerate(o)]


def triage(i, g, f, b, R):
    return [(i, j, round(f(p).intersection(g).area / f(p).union(g).area, 3)
             if p else 0, round(f(p).area / g.area, 3) if p else 0, k,
             round(s, 3)) for j, (p, s, k) in enumerate(R)]


M = model.load(E('SAM')).to('cuda').eval()


def dense(r, w):
    lat, lon, km = (float(r[k]) for k in ('lat', 'lon', 'km'))
    rng, s = np.random.default_rng(zlib.crc32(r['id'].encode())), km / 16
    dy, dx = 1 / 110.54, 1 / 111.32 / math.cos(math.radians(lat))
    for j, (u, v) in enumerate((u, v) for u in np.arange(s / 2, km, s)
                               for v in np.arange(s / 2, km, s)):
        y = lat + (km / 2 - u + rng.uniform(-s, s) / 3) * dy
        x = lon + (v - km / 2 + rng.uniform(-s, s) / 3) * dx
        try:
            a = np.asarray(esri.chip(y, x, 0, get)[0].convert('L'))
            if a[384:640, 384:640].std() < float(E('TEX', 6)):
                continue
            q, sc, k = ask(M, x, y)
        except OSError:
            continue
        if q:
            f, _ = frame(q)
            w.writerow((r['id'], j, round(x, 6), round(y, 6), round(sc, 3),
                        k, round(f(q).area / 1e4, 2), q.simplify(2e-5).wkt))


if mode == 'dense':
    for r in csv.DictReader(open(sys.argv[1])):
        with open(f"{sys.argv[2]}/{r['id']}.csv", 'w') as h:
            w = csv.writer(h)
            w.writerow(('area', 'j', 'lon', 'lat', 'score', 'k', 'ha', 'wkt'))
            dense(r, w)
        print(r['id'], flush=True)
    sys.exit()
w, v = (csv.writer(open(sys.argv[2][:-4] + x, 'w')) for x in ('.csv',
                                                              '-prompts.csv'))
v.writerow(('id', 'lon', 'lat', 'score', 'k'))
w.writerow(('id', 'parent', 'hectares', 'score', 'n_prompts', 'wkt')
           if mode == 'pieces' else
           ('id', 'prompt', 'iou', 'ratio', 'k', 'score'))
for r in csv.DictReader(open(sys.argv[1])):
    t, g = time.time(), shapely.from_wkt(r['wkt'])
    f, b = frame(g)
    rng = np.random.default_rng(zlib.crc32(r['id'].encode()))
    n = 3 if mode == 'triage' else int(np.clip(f(g).area / 4e5, 9, 25))
    P = [shapely.Point(*map(float, q.split())) for q in r.get(
        'points', '').split(';') if q] or [b(p) for p in points(f(g), n, rng)]
    R = []
    for p in P:
        try:
            q, s, k = ask(M, p.x, p.y)
        except OSError:
            q, s, k = None, 0, -1
        R.append((q, s, k) if mode == 'triage' else (q, s, p))
        v.writerow((r['id'], round(p.x, 6), round(p.y, 6), round(s, 3), k))
    w.writerows((pieces if mode == 'pieces' else triage)(
        r['id'], f(g), f, b, R))
    print(r['id'], len(P), round(time.time() - t, 1), flush=True)
