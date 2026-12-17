import csv, os, sys
import shapely
from cut import draw, E, rd

O = sys.argv[1]
os.makedirs(f'{E}/{O}', exist_ok=True)
V = os.environ.get('V', '-v3')
N, C = rd(f'{E}/near.csv'), rd(f'{E}/chips{V}.csv')
ok = {r['id'] for r in csv.DictReader(open(f'{E}/sites{V}.csv'))}
fac = {f['id']: f for f in csv.DictReader(open(os.environ.get(
    'GEOM', f'{E}/fac.csv')))}
A = {i: shapely.from_wkt(fac[i]['wkt']) for i in ok}
for i in sys.argv[2:]:
    g = A[i]
    a, b, c, d = g.bounds
    B = shapely.box(a - .1, b - .06, c + .1, d + .06)
    for r in C[i]:
        z, x0, y0, w, h = (int(r[k]) for k in ('z', 'x0', 'y0', 'w', 'h'))
        o = draw([shapely.from_wkt(n['wkt']) for n in N[i]] +
                 [v for u, v in A.items() if u != i and v.intersects(B)],
                 z, x0, y0, w, h)
        o.paste(0, mask=draw([g], z, x0, y0, w, h).point(lambda v: v * 255))
        o.save(f"{E}/{O}/{i}.{r['k']}.others.png")
