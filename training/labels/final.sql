load spatial;
set geometry_always_xy = true;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table e as select id, placed_at
from read_parquet('https://s3.WAW3-2.cloudferro.com/data-desk-archive/'
  || 'data-desk/source/facility_detections.parquet')
where kind = 'flare' and placed_at like 'S2:%';
create table v as select *, regexp_extract(filename, '([A-Z])-\d+\.csv$', 1)
  pass from read_csv('data/judge/out/*.csv', filename = true,
  all_varchar = true);
create table k as select 'P' pass, * from 'data/judge/p/flares.csv'
union all select 'X', * from 'data/judge/x/flares.csv'
union all select 'C', * from 'data/judge/flares.csv'
union all select 'D', * from 'data/judge/flares.csv';
create table r as select v.id, v.pass, list(coalesce(e.placed_at,
  k.detection)) filter (list_contains(string_split(v.ok, ' '),
  k.n::varchar)) ok
from v left join k on k.id = v.id and k.pass = v.pass
left join e on e.id = k.detection
where v.pass in ('P', 'X') or v.pass in ('C', 'D') and v.id in (select id
  from 'data/fac.csv' where tier = 'new2') group by all;
create table drop_ as select distinct id from v where v.pass in ('P', 'X')
  and verdict = 'reject' and reason in ('nosite', 'multi', 'part');
create table n as select id, st_geomfromtext(wkt) g from 'data/near.csv';
create table f as from 'data/flares.csv'
where source != 'OSM' and id not in (from drop_);
create table ok as from f where sure or ((select count(*) from r
  where r.id = f.id) > 0 and (select bool_and(coalesce(list_contains(r.ok,
  f.detection), false)) from r where r.id = f.id) and not other
  and not exists (from n where n.id = f.id and st_distance(utm(n.g, f.lon,
  f.lat), utm(st_point(f.lon, f.lat), f.lon, f.lat)) < f.metres));
copy (select id, detection, lon, lat, metres, blocks, source from ok
  order by all) to 'data/points-ok.csv';
copy (from drop_) to 'data/dropped.csv';
select source, metres = 0 inside, count(*), count(distinct id)
from ok group by rollup (source, inside) order by all;
select count(*) dropped_sites from drop_;
