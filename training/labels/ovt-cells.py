import csv, os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
import duckdb, numpy as np, shapely
from pyproj import Transformer

E, H = 'data/ovt', .045
R = 's3://overturemaps-us-west-2/release/2026-12-16.0/theme='
W = {'motorway': 15, 'trunk': 15, 'primary': 13, 'secondary': 12,
     'tertiary': 11, 'unclassified': 9, 'residential': 9, 'rail': 9,
     'canal': 12, 'river': 15, 'drain': 6}
Q = {'rd': f"""select coalesce(class, subtype) k, st_astext(geometry) g
from read_parquet('{R}transportation/type=segment/*')
where {{b}} and (subtype = 'rail' and class in ('standard_gauge', 'rail')
  or class in ('{"', '".join(list(W)[:7])}'))""",
     'wa': f"""select subtype k, st_astext(geometry) g
from read_parquet('{R}base/type=water/*')
where {{b}} and subtype in ('canal', 'river', 'drain', 'water', 'reservoir',
  'lake', 'pond')""",
     'bl': f"""select round(st_x(c), 6) x, round(st_y(c), 6) y, m2
from (select st_centroid(geometry) c, st_area_spheroid(geometry) m2
  from read_parquet('{R}buildings/type=building/*') where {{b}})"""}
KW = [('refinery', 'refin'), ('lng_terminal', r'\blng\b|liquefied'),
      ('chemical_plant', r'chem|petrochem|polymer|plastic|fertili|ammonia|'
       r'methanol|olefin|ethylene|化工|石化'),
      ('oil_terminal', r'tank|oil|petrol|fuel|石油'),
      ('processing_plant', r'\bgas\b|gas plant|gas processing'),
      ('steel_plant', r'steel|iron|metallurg|钢'), ('power_plant',
      r'power|電|电厂|energy|thermal'), ('cement_plant', r'cement|水泥')]
T = threading.local()


def con():
    if not hasattr(T, 'c'):
        T.c = duckdb.connect()
        T.c.sql("load spatial; load httpfs; set s3_region = 'us-west-2'; "
                "set geometry_always_xy = true")
    return T.c


def fetch(cx, a, b, c, d):
    bb = f'bbox.xmin < {c} and bbox.xmax > {a} and bbox.ymin < {d} ' \
         f'and bbox.ymax > {b}'
    for k, q in Q.items():
        p = f'{E}/x/{cx}.{k}.parquet'
        if not os.path.exists(p):
            con().sql(f"copy ({q.format(b=bb)}) to '{p}.part' "
                      "(format parquet, compression zstd)")
            os.replace(p + '.part', p)
    return [con().sql(f"from '{E}/x/{cx}.{k}.parquet'").fetchall()
            for k in Q]


def kind(s):
    for k, r in KW:
        if re.search(r, s or '', re.I): return k


def cells(r):
    cx, lon, lat = r['complex'], float(r['lon']), float(r['lat'])
    h = H / np.cos(np.radians(lat))
    a, b, c, d = lon - h, lat - H, lon + h, lat + H
    rd, wa, bl = fetch(f"{r['lon']}_{r['lat']}", a, b, c, d)
    crs = f'EPSG:{32601 + 100 * (lat < 0) + int((lon + 180) // 6)}'
    t1 = Transformer.from_crs(4326, crs, always_xy=True).transform
    t2 = Transformer.from_crs(crs, 4326, always_xy=True).transform
    fw = lambda g: shapely.transform(g, lambda p: np.column_stack(t1(*p.T)))
    bw = lambda g: shapely.transform(g, lambda p: np.column_stack(t2(*p.T)))
    box = fw(shapely.box(a, b, c, d))
    lu = con().sql(f"""select st_astext(g), coalesce(name, '') || ' ' ||
      coalesce(ind, '') || ' ' || coalesce(product, '') || ' ' ||
      coalesce(operator, '') from '{E}/lu.parquet'
      where st_intersects(g, st_makeenvelope({a}, {b}, {c}, {d}))""").fetchall()
    ar = con().sql(f"""select st_astext(g), kind, name from '{E}/arc.parquet'
      where lon between {a - .02} and {c + .02} and lat between {b - .02}
      and {d + .02}""").fetchall()
    LU = [(shapely.make_valid(fw(shapely.from_wkt(g))), n) for g, n in lu]
    IND = shapely.union_all([g for g, _ in LU]).intersection(box)
    lines, ws = [box.exterior, IND.boundary], []
    for k, g in rd + [x for x in wa if x[0] in W]:
        g = fw(shapely.from_wkt(g))
        if g.geom_type.endswith('Polygon'): continue
        lines.append(g)
        ws.append(W.get(k, 9) + 3)
    RT = shapely.STRtree(lines[2:])
    WP = [fw(shapely.from_wkt(g)) for k, g in wa]
    WP = shapely.union_all([shapely.make_valid(g) for g in WP
                            if g.geom_type.endswith('Polygon')]).buffer(5)
    xy = np.array([(x, y) for x, y, _ in bl]).reshape(-1, 2)
    m2 = np.array([m for *_, m in bl])
    if len(xy): xy = np.column_stack(t1(*xy.T))
    AR = [(shapely.make_valid(fw(shapely.from_wkt(g))), k, n) for g, k, n in ar]
    TR = shapely.STRtree([g for g, *_ in AR])
    LT = shapely.STRtree([g for g, _ in LU])
    out, edge = [], box.exterior.buffer(5)
    for f in shapely.get_parts(shapely.polygonize(shapely.get_parts(
            shapely.union_all(lines)))):
        if f.intersects(edge) or not 3e4 <= f.area <= 1.5e7: continue
        if f.intersection(IND).area < .7 * f.area: continue
        e = f.boundary.buffer(.5)
        g = shapely.make_valid(f.difference(shapely.union_all(
            [lines[2 + j].intersection(e).buffer(ws[j]) for j in
             RT.query(e)] + [WP])))
        P = sorted(shapely.get_parts(g), key=lambda p: -p.area)
        if not P or P[0].area < 3e4: continue
        g, frac = P[0], P[0].area / g.area
        g = shapely.make_valid(g.buffer(-3).buffer(3))
        if g.geom_type != 'Polygon' or g.area < 3e4: continue
        built, nb, top = 0, 0, 0
        if len(xy):
            x0, y0, x1, y1 = g.bounds
            s = (xy[:, 0] > x0) & (xy[:, 0] < x1) & (xy[:, 1] > y0) & \
                (xy[:, 1] < y1)
            if s.any():
                q = m2[s][shapely.contains_xy(g, *xy[s].T)]
                built, nb = q.sum() / g.area, len(q)
                top = q.max() / q.sum() if nb else 0
        fac, best, fm = [], (0, None, None), 0
        for j in TR.query(g):
            h, k, n = AR[j]
            o = h.intersection(g).area
            if o > .3 * h.area: fac.append(j)
            if o > best[0]: best = (o, k, n)
            fm = max(fm, min(o / h.area, o / g.area))
        lm = max([min(o / LU[j][0].area, o / g.area) for j in LT.query(g)
                  for o in [LU[j][0].intersection(g).area]] or [0])
        names = ' | '.join(sorted({n.strip() for j in LT.query(g)
                                   for n in [LU[j][1]] if n.strip() and
                                   LU[j][0].intersection(g).area >
                                   .2 * min(LU[j][0].area, g.area)}))[:200]
        k = best[1] if best[0] > .3 * g.area else kind(names) or \
            kind(best[2]) if best[0] > .1 * g.area else kind(names)
        out.append((cx, round(g.area / 1e4, 1), round(built, 3), nb,
                    round(top, 2), round(lm, 2), len(fac),
                    round(fm, 2), k or '', round(frac, 2),
                    names, shapely.set_precision(bw(g), 1e-6).wkt))
    print(cx, len(out), flush=True)
    return out


if __name__ == '__main__':
    os.makedirs(f'{E}/x', exist_ok=True)
    C = list(csv.DictReader(open(f'{E}/cx.csv')))
    with ThreadPoolExecutor(int(os.environ.get('N', 8))) as x, \
            open(f'{E}/cells.csv', 'w') as o:
        w = csv.writer(o)
        w.writerow(('complex', 'ha', 'built', 'nb', 'top', 'lumatch', 'nfac',
                    'fmatch', 'kind', 'frac', 'names', 'wkt'))
        def go(r):
            try: return cells(r)
            except Exception as e: print(r['complex'], e, flush=True); return []
        for r in x.map(go, C[:int(sys.argv[1]) if sys.argv[1:] else None]):
            w.writerows(r)
