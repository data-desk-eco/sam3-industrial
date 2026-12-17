import csv, json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import duckdb, shapely

O, R = 'data/osm', 's3://overturemaps-us-west-2/release/2026-12-16.0/'
T = threading.local()
csv.field_size_limit(1 << 30)
Q = """select '{t}' t, subtype, class, {u} u, st_astext(geometry) g
from read_parquet('{r}theme={t}/type={y}/*')
where bbox.xmin < {c} and bbox.xmax > {a} and bbox.ymin < {d}
  and bbox.ymax > {b} and {w}"""
S = [('transportation', 'segment', 'subclass', "(subtype = 'rail' or class in ("
      "'motorway', 'trunk', 'primary', 'secondary', 'tertiary', "
      "'unclassified', 'residential'))"),
     ('base', 'water', 'null', "subtype in ('canal', 'river', 'drain') and "
      "st_geometrytype(geometry) = 'LINESTRING'")]


def tags(t, s, c, u):
    if t == 'base': return {'waterway': s}
    if s == 'rail': return {'railway': 'rail'}
    return {'highway': c + ('_link' if u == 'link' else '')}


def get(f):
    p = f"{O}/{f['id']}.json"
    if os.path.exists(p): return 1
    if not hasattr(T, 'c'):
        T.c = duckdb.connect()
        T.c.sql("install spatial; load spatial; set s3_region='us-west-2'")
    a, b, c, d = shapely.from_wkt(f['wkt']).bounds
    e = []
    for t, y, u, w in S[:int(os.environ.get('THEMES', 2))]:
        for t_, s, k, u, g in T.c.sql(Q.format(
                t=t, y=y, u=u, w=w, r=R, a=a - .0005, b=b - .0005, c=c + .0005,
                d=d + .0005)).fetchall():
            for q in shapely.get_parts(shapely.from_wkt(g)):
                e.append({'tags': tags(t_, s, k, u), 'geometry': [
                    {'lon': x, 'lat': y_} for x, y_ in q.coords]})
    json.dump({'elements': e}, open(p + '.part', 'w'))
    os.replace(p + '.part', p)
    return 1


os.makedirs(O, exist_ok=True)
F = sorted(csv.DictReader(open(sys.argv[1])), key=lambda f: (
    float(f['hectares']) < 200, f['kind'] not in ('lng_terminal',
    'refinery'), -float(f['hectares'])))
with ThreadPoolExecutor(int(os.environ.get('N', 16))) as x:
    for i, _ in enumerate(x.map(get, F)):
        if i % 50 == 0: print(i, flush=True)
