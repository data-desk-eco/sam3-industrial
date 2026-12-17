import csv, math, os, threading
from concurrent.futures import ThreadPoolExecutor
import duckdb

O = 'data/neg'
R = 's3://overturemaps-us-west-2/release/2026-12-16.0/theme=buildings/' \
    'type=building/*'
C = duckdb.connect()
C.sql("load spatial; load httpfs; set s3_region = 'us-west-2'; set "
      "geometry_always_xy = true; set enable_progress_bar = false; "
      "set memory_limit = '4GB'")
T, K = threading.local(), threading.Lock()
B = {r['id'] for r in csv.DictReader(open(f'{O}/big.csv'))} \
    if os.path.exists(f'{O}/big.csv') else set()
h = open(f'{O}/big.csv', 'a')
w = csv.writer(h)
B or w.writerow(('id', 'n', 'm2'))


def big(r):
    if not hasattr(T, 'c'):
        T.c = C.cursor()
        T.c.sql('set geometry_always_xy = true')
    x, y = float(r['lon']), float(r['lat'])
    a, b = 800 / 111320 / math.cos(math.radians(y)), 800 / 111320
    o = r['id'], *T.c.sql(f"""select count(*), round(coalesce(max(m2), 0))
from (select st_area_spheroid(geometry) m2 from read_parquet('{R}')
  where bbox.xmin < {x + a} and bbox.xmax > {x - a} and bbox.ymin < {y + b}
  and bbox.ymax > {y - b}) where m2 >= 8000""").fetchall()[0]
    with K:
        w.writerow(o)
        h.flush()


S = list(csv.DictReader(open(f'{O}/sites.csv')))
with ThreadPoolExecutor(6) as x:
    list(x.map(big, [r for r in S if r['id'] not in B]))
h.close()
bad = {r['id'] for r in csv.DictReader(open(f'{O}/big.csv')) if r['n'] != '0'}
for f in ('sites', 'chips', 'points', 'class'):
    L = list(csv.reader(open(f'{O}/{f}.csv')))
    csv.writer(open(f'{O}/{f}.csv', 'w')).writerows(
        r for r in L if r[0] not in bad)
for i in bad:
    for e in ('.jpg', '.png', '.others.png'):
        os.path.exists(p := f'{O}/m/{i}.0{e}') and os.remove(p)
print(len(bad), 'dropped of', len(S))
