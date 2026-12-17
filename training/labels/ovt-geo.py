import csv, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import duckdb, numpy as np, shapely
from pyproj import Transformer

E = 'data/ovt'
R = 's3://overturemaps-us-west-2/release/2026-12-16.0/theme='
TH = ('motorway', 'trunk', 'primary', 'secondary', 'tertiary',
      'unclassified', 'residential')
T = threading.local()
c = duckdb.connect()
c.sql("load spatial; load httpfs; set s3_region = 'us-west-2'; "
      "set geometry_always_xy = true; set parquet_metadata_cache = true")
K = c.sql(f"""select * exclude (g), floor(st_x(st_centroid(g)) / .1)::int i,
  floor(st_y(st_centroid(g)) / .1)::int j
from (select *, st_geomfromtext(wkt) g, if(kind in ('refinery',
  'lng_terminal', 'chemical_plant', 'oil_terminal', 'processing_plant',
  'oil_gas_facility', 'gas_storage', 'gas_terminal'), 3,
  if(kind is null, 0, 2)) + 2 * (fmatch >= .5)::int + (ha >= 50)::int
  + (ha >= 200)::int * .5 + (pp >= .3)::int * .5 pre
  from '{E}/m2pre.parquet' where kind not in ('compressor_station',
  'field_station', 'pump_station') or kind is null)
qualify row_number() over (order by pre desc, ha desc)
  <= {int(sys.argv[1]) if sys.argv[1:] else 3000}""")
cols, K = K.columns, K.fetchall()


def con():
    if not hasattr(T, 'c'): T.c = c.cursor()
    return T.c


def tile(rows):
    g0 = shapely.union_all([shapely.from_wkt(r['wkt']) for r in rows])
    a, b, cc, d = g0.bounds
    a, b, cc, d = a - .002, b - .002, cc + .002, d + .002
    bb = f'bbox.xmin < {cc} and bbox.xmax > {a} and bbox.ymin < {d} ' \
         f'and bbox.ymax > {b}'
    rd = con().sql(f"""select coalesce(class, subtype), st_astext(geometry)
      from read_parquet('{R}transportation/type=segment/*') where {bb}
      and (subtype = 'rail' or subtype = 'road' and class not in
      ('footway', 'path', 'steps', 'cycleway', 'pedestrian', 'track',
      'bridleway', 'unknown'))""").fetchall()
    bl = np.array(con().sql(f"""select (bbox.xmin + bbox.xmax) / 2,
      (bbox.ymin + bbox.ymax) / 2, (bbox.xmax - bbox.xmin)
      * (bbox.ymax - bbox.ymin) from read_parquet(
      '{R}buildings/type=building/*') where {bb}""").fetchall()
                  ).reshape(-1, 3)
    lu = [w for (w,) in con().sql(f"""select st_astext(g)
      from '{E}/lu.parquet' where st_intersects(g,
      st_makeenvelope({a}, {b}, {cc}, {d}))""").fetchall()]
    la = (b + d) / 2
    crs = f'EPSG:{32601 + 100 * (la < 0) + int(((a + cc) / 2 + 180) // 6)}'
    t1 = Transformer.from_crs(4326, crs, always_xy=True).transform
    fw = lambda g: shapely.transform(g, lambda p: np.column_stack(t1(*p.T)))
    RD = [(k, fw(shapely.from_wkt(w))) for k, w in rd]
    TR = shapely.STRtree([g for _, g in RD])
    LB = [fw(shapely.from_wkt(w)).boundary for w in lu]
    TL = shapely.STRtree(LB)
    m2 = bl[:, 2] * (111320 ** 2) * np.cos(np.radians(bl[:, 1])) * .8
    xy = np.column_stack(t1(*bl[:, :2].T)) if len(bl) else bl[:, :2]
    out = []
    for r in rows:
        g = shapely.make_valid(fw(shapely.from_wkt(r['wkt'])))
        B = g.boundary
        near, th = [], []
        for j in TR.query(g.buffer(40)):
            k, line = RD[j]
            near.append(line)
            if k in TH or k in ('standard_gauge', 'rail'): th.append(line)
        cut = g.difference(shapely.union_all(th).buffer(8)) if th else g
        cross = sum(p.area >= max(3e4, .1 * g.area)
                    for p in shapely.get_parts(cut)) - 1
        for j in TL.query(g.buffer(40)):
            if not LB[j].equals(B) and LB[j].distance(B) < 40:
                near.append(LB[j])
        U = shapely.union_all(near).buffer(40) if near else None
        edge = B.intersection(U).length / B.length if U else 0
        x0, y0, x1, y1 = g.bounds
        s = (xy[:, 0] > x0) & (xy[:, 0] < x1) & (xy[:, 1] > y0) & \
            (xy[:, 1] < y1)
        q = m2[s][shapely.contains_xy(g, *xy[s].T)] if s.any() else []
        out.append((r['id'], cross, round(edge, 2), len(q),
                    round(sum(q) / g.area, 3)))
    return out


if __name__ == '__main__':
    by = {}
    for r in K:
        r = dict(zip(cols, r))
        by.setdefault((r['i'], r['j']), []).append(r)
    print(len(K), 'candidates', len(by), 'tiles', flush=True)
    new = not os.path.exists(f'{E}/geo.csv')
    done = set() if new else {r['id'] for r in csv.DictReader(
        open(f'{E}/geo.csv'))}
    todo = [[r for r in v if r['id'] not in done] for v in by.values()]
    todo = [v for v in todo if v]
    with ThreadPoolExecutor(int(os.environ.get('N', 12))) as x, \
            open(f'{E}/geo.csv', 'a') as o:
        w = csv.writer(o)
        if new: w.writerow(('id', 'cross', 'edge', 'nbld', 'built'))
        def go(v):
            try: return tile(v)
            except Exception as e: print(v[0]['id'], e, flush=True); return []
        for n, r in enumerate(x.map(go, todo)):
            w.writerows(r); o.flush()
            if n % 50 == 0: print(n, flush=True)
