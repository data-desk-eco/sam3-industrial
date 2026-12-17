load spatial;
set geometry_always_xy = true;
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g
from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table p as select floor(st_x(c) / .02)::int i,
  floor(st_y(c) / .02)::int j, ha
from (select st_centroid(g) c, ha from 'data/ovt/lu.parquet'
  where ha between 2 and 3000);
create table a as select floor(lon / .02)::int i, floor(lat / .02)::int j,
  count(*) filter (sector in ('oil_gas', 'chemical')) n, sum(hectares) ah
from 'data/ovt/arc.parquet' where kind in ('refinery', 'lng_terminal',
  'processing_plant', 'oil_terminal', 'gas_terminal', 'chemical_plant',
  'steel_plant', 'power_plant', 'cement_plant') group by all;
create table g as select i, j, sum(ha) ha from p group by all;
create table s as select g.i, g.j, (select sum(ha) from g h
  where h.i between g.i - 1 and g.i + 1 and h.j between g.j - 1 and g.j + 1)
  ha, (select sum(n) from a where a.i between g.i - 2 and g.i + 2
  and a.j between g.j - 2 and g.j + 2) og, (select sum(ah) from a
  where a.i between g.i - 2 and g.i + 2 and a.j between g.j - 2
  and g.j + 2) ah
from g where ha >= 30;
create table m as from s where ha >= 300 and ah >= 150 and not exists (from s t
  where t.i between s.i - 5 and s.i + 5 and t.j between s.j - 5
  and s.j + 5 and (t.ah > s.ah or t.ah = s.ah and (t.i, t.j) > (s.i, s.j)));
create table k as select m.*, (m.i + .5) * .02 lon, (m.j + .5) * .02 lat,
  (select country from 'data/ovt/arc.parquet' f
  where abs(f.lon - (m.i + .5) * .02) < .3 and abs(f.lat - (m.j + .5) * .02)
  < .3 order by (f.lon - (m.i + .5) * .02) ^ 2 + (f.lat - (m.j + .5) * .02)
  ^ 2 limit 1) country
from m where not exists (from w where st_intersects(w.g,
  st_point((m.i + .5) * .02, (m.j + .5) * .02)));
create table r as select *, row_number() over (partition by country
  order by og > 0 desc, ah desc) cr from k;
copy (select 'C' || lpad(row_number() over (order by og > 0 desc,
  ah desc)::varchar, 3, '0') complex, round(lon, 3) lon,
  round(lat, 3) lat, round(ha) ha, og, round(ah) ah, country
from r where cr <= coalesce(getvariable('per'), 8)
order by og > 0 desc, ah desc
limit coalesce(getvariable('n'), 120)) to 'data/ovt/cx.csv';
select count(*), count(*) filter (og > 0), count(distinct country)
from 'data/ovt/cx.csv';
select country, count(*) n, sum(og) og from 'data/ovt/cx.csv'
group by 1 order by 2 desc;
