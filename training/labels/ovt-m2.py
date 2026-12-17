import re
from importlib.machinery import SourceFileLoader
import duckdb, numpy as np, shapely

kind = SourceFileLoader('c', 'training/labels/ovt-cells.py').load_module().kind
E = 'data/ovt'
c = duckdb.connect()
c.sql("load spatial; set geometry_always_xy = true")
c.sql(f"""create table a as select distinct floor(lon / .02)::int + u i,
  floor(lat / .02)::int + v j from '{E}/arc.parquet', range(-2, 3) r(u),
  range(-2, 3) q(v) where kind not in ('compressor_station',
  'field_station', 'pump_station', 'oil_gas_facility')""")
L = c.sql(f"""select id, ha, coalesce(name, '') || ' ' || coalesce(ind, '')
  || ' ' || coalesce(product, '') || ' ' || coalesce(operator, '') n,
  st_aswkb(g) from '{E}/lu.parquet' l semi join a
  on a.i = floor(st_x(st_centroid(g)) / .02)
  and a.j = floor(st_y(st_centroid(g)) / .02)""").fetchall()
print(len(L), flush=True)
X = [shapely.from_wkt(w) for (w,) in c.sql("""select st_astext(
  st_transform(st_makeenvelope(x0 - 5e3, ytop - 10 * wy - 5e3,
  x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84', true))
  from 'training/labels/ref/areas.csv'
  union all select st_astext(st_buffer(st_geomfromtext(wkt), .05))
  from 'training/labels/ref/bulk.csv'""").fetchall()]
F = [shapely.from_wkt(w) for (w,) in c.sql(
    "select wkt from 'data/fac.csv'").fetchall()]
C = [shapely.from_wkt(w) for (w,) in c.sql(
    f"select wkt from '{E}/m1.parquet'").fetchall()]
A = c.sql(f"""select kind, st_aswkb(g) from '{E}/arc.parquet'""").fetchall()
ha = np.array([r[1] for r in L])
G = shapely.make_valid(shapely.from_wkb([r[3] for r in L]))
P = shapely.centroid(G)
TP, TX, TF = shapely.STRtree(P), shapely.STRtree(X), shapely.STRtree(F + C)
AG = shapely.from_wkb([g for _, g in A])
TA = shapely.STRtree(AG)
i5 = np.nonzero((ha >= 5) & (ha <= 3000))[0]
s, o = TP.query(G[i5], predicate='contains')
inner = np.zeros(len(L))
np.add.at(inner, s, np.where((o != i5[s]) & (ha[o] < ha[i5[s]]), ha[o], 0))
FC = F + C
out = []
for n, j in enumerate(i5):
    g = G[j]
    if inner[n] >= .3 * ha[j] or len(TX.query(g, predicate='intersects')):
        continue
    p = sorted(shapely.get_parts(g), key=lambda q: -q.area)
    if not p or p[0].area < .9 * g.area: continue
    g = p[0]
    pp = 4 * np.pi * g.area / g.length ** 2
    if pp < .12: continue
    if any(g.intersection(FC[k]).area > .5 * min(g.area, FC[k].area)
           for k in TF.query(g)): continue
    best, fm, nf = (0, None), 0, 0
    for k in TA.query(g):
        v = AG[k].intersection(g).area
        if v > .3 * AG[k].area: nf += 1
        if v > best[0]: best = (v, A[k][0])
        fm = max(fm, min(v / AG[k].area, v / g.area))
    kd = best[1] if best[0] > .3 * g.area else kind(L[j][2])
    out.append((L[j][0], round(ha[j], 1), kd, round(fm, 2), nf,
                round(inner[n] / ha[j], 2), round(pp, 2),
                re.sub(r'\s+', ' ', L[j][2]).strip()[:120], g.wkt))
c.sql("create table o (id varchar, ha double, kind varchar, fmatch double, "
      "nfac int, nested double, pp double, names varchar, wkt varchar)")
c.executemany("insert into o values (?, ?, ?, ?, ?, ?, ?, ?, ?)", out)
c.sql(f"copy o to '{E}/m2pre.parquet' (compression zstd)")
print(c.sql("""select kind, count(*), count(*) filter (ha >= 50) ge50
  from o group by 1 order by 2 desc"""))
