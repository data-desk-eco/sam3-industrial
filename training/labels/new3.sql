load spatial;
set geometry_always_xy = true;
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/' || t;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create macro dist(p, q, lon, lat) as st_distance(utm(p, lon, lat),
  utm(q, lon, lat));
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g
from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table f as select * exclude (wkt), st_geomfromtext(wkt) g
from 'data/fac.csv';
create table ok as select f.* from f join 'data/sites.csv' using (id);
create table s as select replace(id, 'FACILITY:', '') id
from read_parquet(a('data-desk/source/outlines.parquet'))
where steps[1] = 'site' and outcome not in ('queued', 'published')
  or list_contains(steps, 'revised') or ("set" = 'grow'
  and (len(adds) > 0 or len(cuts) > 0));
create table all_ as select id, kind, sector, hectares, lat, lon,
  geometry g from read_parquet(a('data-desk/facilities/data.parquet'))
where hectares >= 5;
create table c as select id archive_id, kind, hectares, lat, lon,
  geometry g, regexp_replace(id, '\W', '_', 'g') id
from read_parquet(a('data-desk/facilities/data.parquet'))
where id like 'OSM:%' and hectares between 3 and 3000
  and (sector = 'oil_gas' and kind not in ('well_pad', 'platform')
  or kind = 'chemical_plant') and id not in (from s)
  and id not in (select archive_id from f);
create table c1 as from c where not exists (from w
  where st_intersects(w.g, c.g)) and not exists (from f
  where st_intersects(f.g, c.g) and st_area(st_intersection(f.g, c.g))
  > .5 * least(st_area(f.g), st_area(c.g)));
create table d as select c1.id, count(*) n from c1 join all_ o
  on o.lon between c1.lon - .03 and c1.lon + .03
  and o.lat between c1.lat - .02 and c1.lat + .02
  and dist(c1.g, o.g, c1.lon, c1.lat) <= 1500 group by 1;
create table ra as select distinct c1.id from c1 join ok
  on abs(ok.lon - c1.lon) < .1 and abs(ok.lat - c1.lat) < .06
  and dist(c1.g, ok.g, c1.lon, c1.lat) < 500;
create table k as select c1.*, coalesce(d.n, 0) n,
  if(c1.id in (from ra), 'a', 'b') rule
from c1 left join d using (id)
where c1.id in (from ra) or d.n >= 3
order by n desc, hectares desc limit 700;
create table v as select id, verdict,
  regexp_extract(filename, '([A-Z])-\d+\.csv$', 1) pass
from read_csv('data/judge/out/[ABCD]-*.csv', filename = true,
  all_varchar = true);
create table rc as select id from f where tier = 'new' and id in (select id
  from v where pass in ('A', 'B') group by id
  having count(*) filter (verdict = 'accept') = 1)
  and exists (from f o where o.id != f.id and abs(o.lon - f.lon) < .1
  and abs(o.lat - f.lat) < .06 and dist(o.g, f.g, f.lon, f.lat) < 500);
create table rd as select id from read_csv('data/judge/C-02.csv')
where id not in (select id from v where pass = 'C');
copy (select id, rule, n density from k
  union all select id, 'c', null from rc
  union all select id, 'd', null from rd) to 'data/new3.csv';
create table o as select id, archive_id, kind, tier, hectares, lat, lon, pr,
  st_astext(g) wkt from f
union all select id, archive_id, kind, 'new3', round(hectares, 1), lat, lon,
  row_number() over (order by n desc, hectares desc), st_astext(g) from k;
copy (from o order by all) to 'data/fac.csv';
select rule, count(*) from 'data/new3.csv' group by 1 order by 1;
select kind, count(*), count(*) filter (hectares >= 50) ge50,
  count(*) filter (hectares >= 200) ge200 from k group by rollup (kind)
order by all;
