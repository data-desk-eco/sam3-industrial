load spatial;
set geometry_always_xy = true;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table q as select id, tier, lat, lon, st_geomfromtext(wkt) g
from 'data/fac.csv' join 'data/verdicts.csv' using (id) where pass;
create table n as select id, st_geomfromtext(wkt) g from 'data/near.csv';
.read training/labels/prompts.sql
create table m0 as select q.id, d.*, st_distance(utm(q.g, q.lon, q.lat),
  utm(st_point(d.lon, d.lat), q.lon, q.lat)) metres
from q join d on d.lon between st_xmin(q.g) - .005 and st_xmax(q.g) + .005
  and d.lat between st_ymin(q.g) - .004 and st_ymax(q.g) + .004
where metres <= 300
qualify row_number() over (partition by id, source, round(st_x(utm(
  st_point(d.lon, d.lat), q.lon, q.lat)) / 30), round(st_y(utm(
  st_point(d.lon, d.lat), q.lon, q.lat)) / 30) order by detection) = 1;
create table m as select *, count(*) over (partition by detection) blocks,
  exists (from n where n.id != m0.id and st_contains(n.g,
  st_point(m0.lon, m0.lat))) other
from m0 where (source not in ('EnMAP', 'PRISMA', 'L8') or metres = 0)
  and (not glint or metres = 0 or exists (from d o where o.source = 'OSM'
  and abs(o.lon - m0.lon) < .002 and abs(o.lat - m0.lat) < .0015
  and st_distance(utm(st_point(o.lon, o.lat), m0.lon, m0.lat),
  utm(st_point(m0.lon, m0.lat), m0.lon, m0.lat)) <= 100))
qualify row_number() over (partition by detection order by metres) = 1;
copy (select id, detection, lon, lat, round(metres) metres, blocks, source,
  other, metres = 0 and blocks = 1 sure from m order by all)
to 'data/flares.csv';
select source, metres = 0 inside, count(*) n, count(distinct id) sites
from m group by rollup (source, inside) order by all;
select count(*) filter (not (metres = 0 and blocks = 1)) review,
  count(distinct id) filter (not (metres = 0 and blocks = 1)) sites from m;
