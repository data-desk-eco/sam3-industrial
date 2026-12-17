load spatial;
set geometry_always_xy = true;
create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/data-desk/' || t;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create macro lo(x, z) as x / (256 * 2 ^ z) * 360 - 180;
create macro la(y, z) as
  degrees(atan(sinh(pi() * (1 - 2 * y / (256 * 2 ^ z)))));
create table v as select *, regexp_extract(filename, '([A-Z]\d?)-\d+\.csv$', 1)
  pass from read_csv(['data/judge/out/*.csv',
  'data/ovt/judge/out/*.csv'], filename = true,
  all_varchar = true, union_by_name = true);
create table acc0 as select src.* from src where (select count(*) filter (
  verdict = 'accept') = 2 and count(distinct pass) = 2 from v
  where v.id = src.id and v.pass in (src.p, src.q));
create table pc as select p.id, p.parent, st_geomfromtext(p.wkt) g,
  st_area(st_convexhull(st_geomfromtext(p.pwkt)))
  / st_area(st_geomfromtext(p.pwkt)) sp
from read_csv(['data/pieces.csv'], union_by_name = true) p;
create table cut_ as select a.id from acc0 a join pc using (id)
where pc.sp > 10 or a.hectares < 8 and exists (from pc o
  where o.parent = pc.parent and o.id != pc.id
  and st_distance(o.g, pc.g) < .0004);
create table og as select id, st_geomfromtext(wkt) g from 'data/fac.csv'
where id in (select id from 'data/sites-v3.csv')
union all select id, st_geomfromtext(wkt) from acc0;
create table ov as select b.id from og a join og b on a.id < b.id
  and st_xmin(b.g) < st_xmax(a.g) and st_xmax(b.g) > st_xmin(a.g)
  and st_ymin(b.g) < st_ymax(a.g) and st_ymax(b.g) > st_ymin(a.g)
  and st_intersects(a.g, b.g) where b.id in (select id from acc0)
  and st_area(st_intersection(a.g, b.g)) > .2 * least(st_area(a.g),
  st_area(b.g));
create table acc as from acc0 where id not in (from cut_)
  and id not in (from ov) and id not in (select id from read_csv(
  ['data/prop/whole.csv', 'data/prop/cut.csv'],
  union_by_name = true));
create table fc as select id, country, lon, lat
from 'data/fac-country.parquet';
create table r as select v.id, v.pass, list(nf.detection) filter (
  list_contains(string_split(v.ok, ' '), nf.n::varchar)) ok
from v join acc using (id) left join nf on nf.id = v.id and nf.p = acc.p
where v.pass in (acc.p, acc.q) group by all;
create table p0 as select cf.* from cf join acc using (id)
where metres = 0 and blocks = 1 or (select bool_and(coalesce(list_contains(
  r.ok, cf.detection), false)) from r where r.id = cf.id);
create table pts as select * from (from 'data/points-ok-v3.csv'
  union all by name from p0)
qualify row_number() over (partition by detection order by metres, id) = 1;
create table x as select st_transform(st_makeenvelope(x0, ytop - 10 * wy,
  x0 + 10 * wx, ytop), crs, 'OGC:CRS84', true) g
from 'training/labels/ref/areas.csv'
where name in (select split_part(l, ' ', 1) from read_csv([
  'training/labels/ref/reserve', 'training/labels/ref/blind'],
  delim = '\t', header = false, columns = {'l': 'varchar'}))
union all select st_geomfromtext(wkt) from 'training/labels/ref/bulk.csv';
create table s as select o.id, o.kind, o.tier, o.hectares, o.lat, o.lon,
  o.region, st_geomfromtext(f.wkt) g from 'data/sites-v3.csv' o
join 'data/fac.csv' f using (id)
union all select acc.id, acc.kind, acc.tier, acc.hectares, acc.lat, acc.lon,
  case when acc.lon between -97.6 and -88.5 and acc.lat between 27 and 31.2
  then 'US Gulf coast' when c.country = 'United States' then 'US other'
  else c.country end, st_geomfromtext(acc.wkt)
from acc left join (select a.id, coalesce(any_value(f.country) filter (
  f.id = s.archive_id), arg_min(f.country, (f.lon - a.lon) ^ 2
  + (f.lat - a.lat) ^ 2)) country from acc a join src s using (id)
  join fc f on abs(f.lon - a.lon) < .3 and abs(f.lat - a.lat) < .3
  group by a.id) c using (id);
create table hold(name varchar, x0 double, y0 double, x1 double, y1 double);
insert into hold values ('Rotterdam', 3.9, 51.8, 4.6, 52.05),
  ('Dongying', 118.6, 37.8, 119.3, 38.4), ('Mesaieed', 51.4, 24.8, 51.7, 25.1),
  ('Ufa', 55.8, 54.7, 56.3, 55.1);
create table e as select a.id a, b.id b, st_distance(utm(a.g, a.lon, a.lat),
  utm(b.g, a.lon, a.lat)) d from s a join s b on a.id != b.id
  and abs(a.lon - b.lon) < .2 and abs(a.lat - b.lat) < .12 where d < 1e4;
create table cc as with recursive r(id, g) as (select id, id from s
  union select e.b, r.g from r join e on r.id = e.a)
select id, min(g) "group" from r group by id;
create table asa as select st_transform(st_buffer(st_makeenvelope(x0,
  ytop - 10 * wy, x0 + 10 * wx, ytop), 3e4), crs, 'OGC:CRS84', true) g
from 'training/labels/ref/areas.csv' where name = 'asaluyeh';
create table gs as select "group", if(bool_or(region = 'Iran' or exists (
  from hold where s.lon between x0 and x1 and s.lat between y0 and y1))
  and not bool_or(st_intersects(s.g, (select g from asa))), 'val', 'train')
  split from cc join s using (id) group by 1;
create table c as select c.*, split, st_makeenvelope(lo(x0, z),
  la(y0 + h, z), lo(x0 + c.w, z), la(y0, z)) g
from (from 'data/chips-v3.csv' union all by name from ch) c
join cc using (id) join gs using ("group");
create table bad as select id, k from c where exists (from x
  where st_intersects(x.g, c.g)) or split = 'train' and exists (from c o
  where o.split = 'val' and st_intersects(o.g, c.g));
create table ok as from c where not exists (from bad
  where bad.id = c.id and bad.k <= c.k);
copy (from bad order by all) to 'data/skipped-v5.csv';
create table t as select s.id, kind, tier, hectares, lat, lon, region, split,
  "group", (select count(*) from e where e.a = s.id and d < 500) neighbours,
  (select count(*) from pts where pts.id = s.id) flares,
  (hectares >= 50)::int + (hectares >= 200)::int + (hectares >= 1e3)::int sc
from s join cc using (id) join gs using ("group")
where s.id in (select id from ok);
create table wc as select sc, count(*) / sum(count(*)) over ()
  / count(*) filter (flares > 0) w from t where split = 'train' group by sc;
create table dr as select id from t where tier = 'prop'
  and (hectares < 5 or hectares < 8 and neighbours > 0);
copy (select t.* exclude (sc), if(flares > 0, round(coalesce(w, 0) * 1e3, 4),
  1) w from t left join wc using (sc) where id not in (from dr) order by id)
to 'data/sites-v5.csv';
copy (select * exclude (split, g) from ok where id not in (from dr)
  order by id, k) to 'data/chips-v5.csv';
copy (select id, detection, lon, lat, metres, blocks, source from pts
  where id not in (from dr) order by all) to 'data/points-ok-v5.csv';
copy (from dr order by id) to 'data/dropped-small-v5.csv';
select split, count(*) n, count(*) filter (hectares >= 200) big,
  count(*) filter (neighbours > 0) adj, count(*) filter (flares > 0) pr
from 'data/sites-v5.csv' group by 1;
select tier, count(*) from 'data/sites-v5.csv' group by 1 order by 1;
select count(*) cut_pieces from cut_;
select count(*) overlapping from ov;
select count(*) skipped_levels, count(*) filter (k = 0) skipped_sites
from bad;
