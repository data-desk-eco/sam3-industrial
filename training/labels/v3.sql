load spatial;
set geometry_always_xy = true;
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/data-desk/' || t;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create macro lo(x, z) as x / (256 * 2 ^ z) * 360 - 180;
create macro la(y, z) as
  degrees(atan(sinh(pi() * (1 - 2 * y / (256 * 2 ^ z)))));
create table v as select *, regexp_extract(filename, '([A-Z])-\d+\.csv$', 1)
  pass from read_csv('data/judge/out/[A-F]-*.csv', filename = true,
  all_varchar = true);
create table n3 as select n.id, n.rule, f.tier from 'data/new3.csv' n
join 'data/fac.csv' f using (id);
create table need as select id, rule, unnest(case rule when 'c'
  then ['A', 'B', 'E'] when 'd' then ['D', 'E'] else ['E', 'F'] end) pass
from n3;
create table acc as select id, any_value(rule) rule from need
left join v using (id, pass) group by id
having count(v.id) filter (verdict = 'accept') >= 2
  and count(v.id) filter (verdict = 'reject' and pass in ('E', 'F'))
  = 0;
create table k as select 'E' pass, * from 'data/judge/e/flares.csv'
union all select 'F', * from 'data/judge/e/flares.csv';
create table r as select v.id, v.pass, list(k.detection)
  filter (list_contains(string_split(v.ok, ' '), k.n::varchar)) ok
from v join acc using (id) left join k on k.id = v.id and k.pass = v.pass
where v.pass in ('E', 'F') group by all;
create table p as select f.* from 'data/flares3.csv' f join acc
  using (id) where detection not in (select detection
  from 'data/points-ok.csv') and (metres = 0 and blocks = 1
  or (select bool_and(coalesce(list_contains(r.ok, f.detection), false))
  from r where r.id = f.id));
copy (from 'data/points-ok.csv' union all by name from p order by all)
to 'data/points-ok-v3.csv';
create table x as select st_transform(st_makeenvelope(x0, ytop - 10 * wy,
  x0 + 10 * wx, ytop), crs, 'OGC:CRS84', true) g
from 'training/labels/ref/areas.csv'
union all select st_geomfromtext(wkt) from 'training/labels/ref/bulk.csv';
create table old as select * exclude (w) from 'data/sites.csv';
create table s as select f.id, f.kind, f.tier, f.hectares, f.lat, f.lon,
  st_geomfromtext(f.wkt) g, case when f.lon between -97.6 and -88.5
  and f.lat between 27 and 31.2 then 'US Gulf coast'
  when c.country = 'United States' then 'US other' else c.country end region
from 'data/fac.csv' f join acc using (id) left join (select id, country
  from read_parquet(a('facilities/data.parquet'))) c on c.id = f.archive_id;
create table e as select a.id a, b.id b, st_distance(utm(a.g, a.lon, a.lat),
  utm(b.g, a.lon, a.lat)) d
from (select id, lat, lon, g from s union all select o.id, o.lat, o.lon,
  st_geomfromtext(f.wkt) from old o join 'data/fac.csv' f using (id)) a
join (select id, lat, lon, g from s union all select o.id, o.lat, o.lon,
  st_geomfromtext(f.wkt) from old o join 'data/fac.csv' f using (id)) b
  on a.id != b.id and abs(a.lon - b.lon) < .2 and abs(a.lat - b.lat) < .12
where d < 1e4 and (a.id in (select id from s) or b.id in (select id from s));
create table cc as with recursive r(id, g) as (select id, id from s
  union select e.b, r.g from r join e on r.id = e.a)
select id, min(g) g from r group by id;
create table sp as select s.id, coalesce((select min(o.split) from cc c2
  join old o on o.id = c2.id where c2.g = cc.g), if(s.region in (
  'US Gulf coast', 'Mexico', 'Venezuela', 'Italy', 'Netherlands', 'Iran',
  'Qatar', 'Kazakhstan', 'India', 'Nigeria'), 'val', 'train')) split,
  (select count(distinct o.split) from cc c2 join old o on o.id = c2.id
  where c2.g = cc.g) splits, coalesce((select min(o."group") from cc c2
  join old o on o.id = c2.id where c2.g = cc.g), cc.g) "group"
from s join cc using (id);
create table cn as select c.*, sp.split, st_makeenvelope(lo(x0, z),
  la(y0 + h, z), lo(x0 + c.w, z), la(y0, z)) g
from 'data/chips-new3.csv' c join sp using (id) where splits <= 1;
create table co as select c.*, o.split, st_makeenvelope(lo(x0, z),
  la(y0 + h, z), lo(x0 + c.w, z), la(y0, z)) g
from 'data/chips-v2.csv' c join old o using (id);
create table bad as select id, k from cn where exists (from x
  where st_intersects(x.g, cn.g)) or exists (from co where co.split !=
  cn.split and st_intersects(co.g, cn.g)) or exists (from cn o
  where o.split != cn.split and st_intersects(o.g, cn.g));
create table ok as from cn where id not in (select id from bad where k = 0)
  and not exists (from bad where bad.id = cn.id and bad.k <= cn.k);
copy (select * exclude (split, g) from co union all
  select * exclude (split, g) from ok order by id, k)
to 'data/chips-v3.csv';
copy (select id, k from bad union all select id, null from sp
  where splits > 1) to 'data/skipped-v3.csv';
create table t as select id, kind, tier, hectares, lat, lon, region, split,
  "group", neighbours, flares from old
union all select s.id, kind, tier, hectares, lat, lon, region, split,
  "group", (select count(*) from e where e.a = s.id and d < 500),
  (select count(*) from p where p.id = s.id)
from s join sp using (id) where s.id in (select id from ok);
create table wc as select (hectares >= 50)::int + (hectares >= 200)::int
  + (hectares >= 1e3)::int c, count(*) / sum(count(*)) over ()
  / count(*) filter (flares > 0) w from t where split = 'train' group by c;
copy (select t.*, if(flares > 0, round(coalesce(w, 0) * 1e3, 4), 1) w
  from t left join wc on wc.c = (hectares >= 50)::int + (hectares >= 200)::int
  + (hectares >= 1e3)::int order by id) to 'data/sites-v3.csv';
select tier, split, count(*), count(*) filter (flares > 0) pr
from 'data/sites-v3.csv' group by rollup (tier, split) order by all;
select count(*) skipped from 'data/skipped-v3.csv';
