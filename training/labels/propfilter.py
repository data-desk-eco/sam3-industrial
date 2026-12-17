import csv, math
import numpy as np, shapely
from pyproj import Transformer

csv.field_size_limit(1 << 30)
E = 'data'
T = Transformer.from_crs(4326, 3857, always_xy=True).transform
m = lambda g: shapely.transform(g, lambda p: np.column_stack(T(*p.T)))
P = {r['id']: r for r in csv.DictReader(open(f'{E}/prop.csv'))}
W, C = [], []
for i, r in P.items():
    g, p = shapely.from_wkt(r['wkt']), shapely.from_wkt(r['pwkt'])
    if g.area > .8 * p.area:
        W.append((i, r['parent'], round(g.area / p.area, 3))); continue
    k = math.cos(math.radians(float(r['lat'])))
    G, B = m(g).simplify(2), m(p).boundary
    for q in shapely.get_parts(G):
        xy = np.asarray(q.exterior.coords)
        for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
            dx, dy = abs(x2 - x1), abs(y2 - y1)
            if min(dx, dy) < .02 * max(dx, dy) and max(dx, dy) * k > 300 and \
                    B.distance(shapely.Point((x1 + x2) / 2, (y1 + y2) / 2)) \
                    * k > 20:
                C.append((i, r['parent'], round(max(dx, dy) * k))); break
        else: continue
        break
for f, L, h in (('whole', W, 'share'), ('cut', C, 'metres')):
    w = csv.writer(open(f'{E}/prop/{f}.csv', 'w'))
    w.writerow(('id', 'parent', h)); w.writerows(L)
print(len(W), 'whole', len(C), 'cut', len(P) - len(W) - len(C), 'kept')
