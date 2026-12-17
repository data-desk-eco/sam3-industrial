load spatial;
set geometry_always_xy = true;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table q as select id, lat, lon, st_geomfromtext(wkt) g
from 'data/fac.csv' where id in (select id from 'data/new3.csv');
.read training/labels/prompts.sql
create table m as select q.id, d.*, st_distance(utm(q.g, q.lon, q.lat),
  utm(st_point(d.lon, d.lat), q.lon, q.lat)) metres
from q join d on d.lon between st_xmin(q.g) - .005 and st_xmax(q.g) + .005
  and d.lat between st_ymin(q.g) - .004 and st_ymax(q.g) + .004
where metres <= 300
qualify row_number() over (partition by id, source, round(st_x(utm(
  st_point(d.lon, d.lat), q.lon, q.lat)) / 30), round(st_y(utm(
  st_point(d.lon, d.lat), q.lon, q.lat)) / 30) order by detection) = 1;
copy (select id, detection, lon, lat, round(metres) metres,
  count(*) over (partition by detection) blocks, source from m
  where source != 'OSM' and (source not in ('EnMAP', 'PRISMA', 'L8')
  or metres = 0) and (not glint or metres = 0 or exists (from d o
  where o.source = 'OSM' and abs(o.lon - m.lon) < .002
  and abs(o.lat - m.lat) < .0015 and st_distance(utm(st_point(o.lon,
  o.lat), m.lon, m.lat), utm(st_point(m.lon, m.lat), m.lon, m.lat)) <= 100))
  order by all) to 'data/flares3.csv';
select source, count(*), count(distinct id) from 'data/flares3.csv'
group by 1;
