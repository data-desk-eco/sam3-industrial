load spatial;
set geometry_always_xy = true;
select setseed(.42);
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/data-desk/' || t;
create table s as from 'data/sites-v4.csv';
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g, name from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05), 'bulk'
from 'training/labels/ref/bulk.csv';
create table hold(name varchar, lon double, lat double, r varchar);
insert into hold values ('Rotterdam', 4.2, 51.92, 'Netherlands'),
  ('Dongying', 118.95, 38.1, 'China'), ('Mesaieed', 51.55, 24.97, 'Qatar'),
  ('Ufa', 56.03, 54.85, 'Russian Federation');
create table ir as select st_geomfromtext(wkt) g from 'data/neg/iran.csv';
create table an as select id, lon, lat, 'train' split, 8 n, region from s
where split = 'train'
union all select id, lon, lat, 'val', 20, region from s where region = 'Iran'
  and st_distance(st_point(lon, lat), (select g from w where name =
  'asaluyeh')) * 111320 * cos(radians(lat)) > 45e3
union all select name, lon, lat, 'val', 400, r from hold;
create table p0 as select row_number() over () c, an.id anchor, split,
  region, if(an.n = 400, 15e3 * sqrt(random()), 3e3 + 12e3 * random()) d,
  2 * pi() * random() t, lon, lat
from an, range(an.n);
create table p as select c, anchor, split, region,
  lon + d * sin(t) / (111320 * cos(radians(lat))) lon,
  lat + d * cos(t) / 111320 lat from p0;
alter table p add column pt geometry;
update p set pt = st_point(lon, lat);
create macro bx(dm) as st_makeenvelope(
  lon - dm / (111320 * cos(radians(lat))), lat - dm / 111320,
  lon + dm / (111320 * cos(radians(lat))), lat + dm / 111320);
create table ind as
select st_geomfromtext(wkt) g, 'fac' src from 'data/fac.csv'
union all select st_geomfromtext(wkt), 'near' from 'data/near.csv'
union all select g, 'ovt' from 'data/ovt/lu.parquet'
union all select geometry, 'arc' from read_parquet(a('facilities/data.parquet'))
union all select st_buffer(st_point(lon, lat), sqrt(hectares * 1e4 / pi())
  * 1.5 / 111320 / cos(radians(lat))), 'site' from s
union all select st_point(lon, lat), 'flare'
from read_parquet(a('flares/data.parquet'))
union all select st_point(lon, lat), 'det'
from read_parquet(a('source/facility_detections.parquet'));
create table pb as select c, lon, lat, pt, bx(1500) b from p;
create table bad as select distinct pb.c from pb join ind
  on st_intersects(ind.g, pb.b)
where st_distance(ind.g, pb.pt) * 111320 * cos(radians(pb.lat)) < 1500
union select c from p where exists (from w where st_intersects(w.g, p.pt))
union select c from p where split = 'train' and (exists (from ir
  where st_intersects(ir.g, p.pt)) or exists (from s where s.split = 'val'
  and abs(s.lat - p.lat) < .5 and st_distance(st_point(s.lon, s.lat), p.pt)
  * 111320 * cos(radians(p.lat)) < 30e3) or exists (from hold h where
  abs(h.lat - p.lat) < .5 and st_distance(st_point(h.lon, h.lat), p.pt)
  * 111320 * cos(radians(p.lat)) < 45e3))
union select c from p where split = 'val' and exists (from s
  where s.split = 'train' and abs(s.lat - p.lat) < .5
  and st_distance(st_point(s.lon, s.lat), p.pt)
  * 111320 * cos(radians(p.lat)) < 20e3)
union select c from p where split = 'val' and anchor not in (select name
  from hold) and not exists (from ir where st_intersects(ir.g, p.pt));
copy (select c, anchor, split, region, round(lon, 6) lon, round(lat, 6) lat
from p
  where c not in (from bad) order by c) to 'data/neg/cand.csv';
select split, count(*) n, count(*) filter (c not in (from bad)) ok
from p group by 1;
