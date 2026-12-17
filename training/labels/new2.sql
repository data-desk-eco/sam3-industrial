load spatial;
set geometry_always_xy = true;
.read training/labels/prompts.sql
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g
from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table f as select * exclude (wkt), st_geomfromtext(wkt) g
from 'data/fac.csv' where tier != 'new2';
create table s as select replace(id, 'FACILITY:', '') id
from read_parquet(a('data-desk/source/outlines.parquet'))
where steps[1] = 'site' and outcome not in ('queued', 'published')
  or list_contains(steps, 'revised') or ("set" = 'grow'
  and (len(adds) > 0 or len(cuts) > 0));
create table c as select id archive_id, kind, hectares, lat, lon,
  geometry g, regexp_replace(id, '\W', '_', 'g') id
from read_parquet(a('data-desk/facilities/data.parquet'))
where id like 'OSM:%' and hectares between 3 and 3000 and kind in (
  'refinery', 'lng_terminal', 'processing_plant', 'oil_terminal',
  'gas_terminal', 'gas_storage', 'oil_gas_facility', 'compressor_station',
  'field_station', 'pump_station') and (hectares >= 5 or kind in (
  'refinery', 'lng_terminal', 'processing_plant', 'oil_terminal',
  'gas_terminal')) and id not in (from s)
  and id not in (select archive_id from f);
create table k as from c where exists (from d
  where d.lon between st_xmin(c.g) - .005 and st_xmax(c.g) + .005
  and d.lat between st_ymin(c.g) - .004 and st_ymax(c.g) + .004
  and st_distance(utm(c.g, c.lon, c.lat),
  utm(st_point(d.lon, d.lat), c.lon, c.lat)) <= 300)
  and not exists (from w where st_intersects(w.g, c.g))
  and not exists (from f where st_intersects(f.g, c.g) and st_area(
  st_intersection(f.g, c.g)) > .5 * least(st_area(f.g), st_area(c.g)));
create table o as select id, archive_id, kind, tier, hectares, lat, lon, pr,
  st_astext(g) wkt from f
union all select id, archive_id, kind, 'new2', round(hectares, 1), lat, lon,
  row_number() over (order by kind in ('refinery', 'lng_terminal',
  'processing_plant', 'gas_terminal', 'oil_terminal') desc, hectares desc),
  st_astext(g) from k;
copy (from o order by all) to 'data/fac.csv';
select kind, count(*), round(median(hectares)) from k group by rollup (kind)
order by all;
