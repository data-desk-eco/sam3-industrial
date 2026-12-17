load spatial;
set geometry_always_xy = true;
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/data-desk/' || t;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create macro lo(x, z) as x / (256 * 2 ^ z) * 360 - 180;
create macro la(y, z) as
  degrees(atan(sinh(pi() * (1 - 2 * y / (256 * 2 ^ z)))));
create table x as select st_transform(st_makeenvelope(x0, ytop - 10 * wy,
  x0 + 10 * wx, ytop), crs, 'OGC:CRS84', true) g
from 'training/labels/ref/areas.csv'
union all select st_geomfromtext(wkt) from 'training/labels/ref/bulk.csv';
create table grey as select id, k from 'data/grey.csv' where bad;
create table s as select f.*, st_geomfromtext(wkt) g, c.country,
  case when lon between -97.6 and -88.5 and lat between 27 and 31.2
  then 'US Gulf coast' when c.country = 'United States' then 'US other'
  else c.country end region
from 'data/fac.csv' f join 'data/verdicts.csv' v using (id)
left join (select id, country from read_parquet(a('facilities/data.parquet')))
  c on c.id = f.archive_id
where v.pass and id not in (select id from grey where k = 0)
  and id not in (select id from 'data/dropped.csv');
create table e as select a.id a, b.id b, st_distance(utm(a.g, a.lon, a.lat),
  utm(b.g, a.lon, a.lat)) d from s a join s b on a.id != b.id
  and abs(a.lon - b.lon) < .2 and abs(a.lat - b.lat) < .12 where d < 1e4;
create table cc as with recursive r(id, g) as (select id, id from s
  union select e.b, r.g from r join e on r.id = e.a)
select id, min(g) "group" from r group by id;
create table gs as select "group", if(bool_or(region in ('US Gulf coast',
  'Mexico', 'Venezuela', 'Italy', 'Netherlands', 'Iran', 'Qatar',
  'Kazakhstan', 'India', 'Nigeria')), 'val', 'train') split
from cc join s using (id) group by 1;
create table c as select c.*, split, st_makeenvelope(lo(x0, z),
  la(y0 + h, z), lo(x0 + w, z), la(y0, z)) g
from 'data/chips.csv' c join cc using (id) join gs using ("group")
where (id, k) not in (from grey);
create table bad as select id, k from c where exists (from x
  where st_intersects(x.g, c.g)) or split = 'train' and exists (from c v
  where v.split = 'val' and st_intersects(v.g, c.g));
create table ok as from c where (id, k) not in (from bad) and id not in
  (select id from bad where k = 0) qualify k = row_number() over (
  partition by id order by k) - 1;
copy (select * exclude (split, g) from ok order by id, k)
to 'data/chips.csv';
create table t as select id, kind, tier, hectares, lat, lon, region, split,
  "group", (select count(*) from e where a = s.id and d < 500) neighbours,
  (select count(*) from 'data/points-ok.csv' l where l.id = s.id) flares,
  (hectares >= 50)::int + (hectares >= 200)::int + (hectares >= 1e3)::int c
from s join cc using (id) join gs using ("group")
where id in (select id from ok);
create table wc as select c, count(*) / sum(count(*)) over ()
  / count(*) filter (flares > 0) w
from t where split = 'train' group by c;
copy (select t.* exclude (c), if(flares > 0, round(coalesce(w, 0) * 1e3, 4),
  1) w from t left join wc using (c) order by id) to 'data/sites.csv';
select split, count(*) n, count(*) filter (hectares > 200) big,
  count(*) filter (flares > 0) prompted, count(distinct region) regions
from 'data/sites.csv' group by 1;
select count(*) bad_levels, count(*) filter (k = 0) bad_sites from bad;
