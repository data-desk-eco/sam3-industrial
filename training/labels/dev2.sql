load spatial;
set geometry_always_xy = true;
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/' || t;
create table n as select name from 'training/labels/ref/areas.csv'
where name not in (select split_part(l, ' ', 1)
from read_csv(['training/labels/ref/reserve',
  'training/labels/ref/blind'], delim = '\t', header = false,
  columns = {'l': 'varchar'}));
create table win as select name, st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g, name in (select name from n) dev
from 'training/labels/ref/areas.csv';
create table w as select g from win where not dev
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table s as select replace(id, 'FACILITY:', '') id
from read_parquet(a('data-desk/source/outlines.parquet'))
where steps[1] = 'site' and outcome not in ('queued', 'published')
  or list_contains(steps, 'revised') or ("set" = 'grow'
  and (len(adds) > 0 or len(cuts) > 0));
create table c as select id archive_id, kind, hectares, lat, lon,
  geometry g, regexp_replace(id, '\W', '_', 'g') id
from read_parquet(a('data-desk/facilities/data.parquet'))
where id like 'OSM:%' and hectares between 3 and 3000 and (kind in (
  'refinery', 'lng_terminal', 'processing_plant', 'oil_terminal',
  'gas_terminal') or hectares >= 5 and (sector = 'oil_gas' and kind not in
  ('well_pad', 'platform') or kind in ('chemical_plant', 'steel_plant',
  'power_plant', 'cement_plant'))) and id not in (from s)
  and regexp_replace(id, '\W', '_', 'g') not in (select id
  from 'data/dev.csv');
create table k as select c.*, any_value(win.name) win from c join win
  on win.dev and st_intersects(win.g, c.g)
where not exists (from w where st_intersects(w.g, c.g))
  and c.id not in (select id from 'data/sites-v3.csv') group by all;
create table o as select id, archive_id, kind, 'dev2' tier,
  round(hectares, 1) hectares, lat, lon, row_number() over (
  order by hectares desc) pr, st_astext(g) wkt, win
from k;
copy (from o order by pr) to 'data/dev2.csv';
select win, count(*) n, count(*) filter (hectares >= 200) big from o
group by rollup (win) order by n desc;
select kind, count(*) from o group by 1 order by 2 desc;
