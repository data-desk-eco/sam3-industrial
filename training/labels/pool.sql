load spatial;
set geometry_always_xy = true;
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/data-desk/' || t;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g
from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table s as select replace(id, 'FACILITY:', '') id, "set", outcome,
  geometry g, list_contains(steps, 'revised') or ("set" != 'heavy'
  and (len(adds) > 0 or len(cuts) > 0)) revised
from read_parquet(a('source/outlines.parquet')) where steps[1] = 'site';
create table j as from s where outcome = 'published'
  and (id like '%OSM:%' or "set" = 'lng');
create table c as select id, kind, hectares, lat, lon, geometry g
from read_parquet(a('facilities/data.parquet'));
create table o as
select id archive_id, kind, hectares, lat, lon, g, 'inspected' tier from c
where id in (select id from '../pelican/training/labels.parquet'
  where phase = 'data') and id not in (select id from j where revised)
union all by name
select j.id archive_id, coalesce(c.kind, if(j."set" = 'lng', 'lng_terminal',
  null)) kind, st_area_spheroid(j.g) / 1e4 hectares,
  st_y(st_centroid(j.g)) lat, st_x(st_centroid(j.g)) lon, j.g,
  'judged' tier
from j left join c using (id) where not revised
union all by name
select id archive_id, kind, hectares, lat, lon, g, 'new' tier from c
where id like 'OSM:%' and id not in (select id from s where outcome != 'queued'
  and (outcome != 'published' or revised));
create table q0 as select regexp_replace(archive_id, '\W', '_', 'g') id, *,
  kind in ('refinery', 'lng_terminal', 'processing_plant', 'gas_terminal',
  'oil_terminal') big
from o where hectares between 3 and 3000 and kind in ('refinery',
  'lng_terminal', 'processing_plant', 'oil_terminal', 'gas_terminal',
  'gas_storage', 'oil_gas_facility', 'compressor_station', 'field_station',
  'pump_station') and not exists (from w where st_intersects(w.g, o.g))
qualify row_number() over (partition by archive_id order by tier) = 1;
create table d as select id detection, lon, lat,
  if(placed_at like 'S2:%', 'S2', 'VIIRS') source
from read_parquet(a('source/facility_detections.parquet'))
where kind = 'flare'
union by name select 'S2:' || id detection, lon, lat, 'S2' source
from read_parquet(a('flares/data.parquet')) where provider = 'data-desk'
  and not list_contains(flags, 'likely_glint') and 'S2:' || id not in
  (select placed_at from read_parquet(a('source/facility_detections.parquet')));
create table m as select q0.id, d.*, st_distance(utm(q0.g, q0.lon, q0.lat),
  utm(st_point(d.lon, d.lat), q0.lon, q0.lat)) metres
from q0 join d on d.lon between st_xmin(q0.g) - .005 and st_xmax(q0.g) + .005
  and d.lat between st_ymin(q0.g) - .004 and st_ymax(q0.g) + .004
where metres <= 300;
create table q1 as from q0 where big or (hectares >= 5
  and id in (select id from m));
create table q2 as from q1 where tier != 'new' or not exists (from q1 k
  where k.tier != 'new' and st_intersects(k.g, q1.g) and st_area(
  st_intersection(k.g, q1.g)) > .5 * least(st_area(k.g), st_area(q1.g)));
create table adj as select distinct a.id from q2 a join q2 b
  on a.id != b.id and st_xmin(b.g) < st_xmax(a.g) + .006
  and st_xmax(b.g) > st_xmin(a.g) - .006 and st_ymin(b.g) < st_ymax(a.g) + .005
  and st_ymax(b.g) > st_ymin(a.g) - .005
where st_distance(utm(a.g, a.lon, a.lat), utm(b.g, a.lon, a.lat)) < 500;
create table r as select *, row_number() over (order by kind = 'lng_terminal'
  desc, kind in ('refinery', 'processing_plant') and id in (select id from m)
  desc, id in (from adj) desc, hectares desc) pr
from q2 where tier = 'new';
create table q as select q2.* exclude (big), r.pr from q2 left join r using (id)
where q2.tier != 'new' or r.pr <= coalesce(getvariable('n'), 1200);
copy (select id, archive_id, kind, tier, round(hectares, 1) hectares, lat,
  lon, pr, st_astext(g) wkt from q order by all) to 'data/fac.csv';
create table fl as select id, detection, lon, lat, round(metres) metres,
  count(*) over (partition by detection) blocks, source
from m where id in (select id from q);
copy (from fl order by all) to 'data/flares.csv';
copy (select q.id, st_astext(c.g) wkt from q join c
  on st_xmax(c.g) > q.lon - .05 and st_xmin(c.g) < q.lon + .05
  and st_ymax(c.g) > q.lat - .03 and st_ymin(c.g) < q.lat + .03
  and c.hectares >= 1 and c.id != q.archive_id
  where not st_equals(c.g, q.g)) to 'data/near.csv';
select tier, kind, count(*) n, count(*) filter (id in (select id from fl)) f,
  count(*) filter (id in (from adj)) adj, round(median(hectares)) ha
from q group by rollup (tier, kind) order by all;
select source, metres = 0 inside, blocks > 1 shared, count(*) n,
  count(distinct detection) d from fl group by all order by all;
