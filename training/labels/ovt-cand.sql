load spatial;
set geometry_always_xy = true;
create table k as select * exclude (wkt), st_geomfromtext(wkt) g, wkt
from (from 'data/ovt/m1.parquet' union all by name
  from 'data/ovt/m2.parquet');
create table ct as select k.id, (select country
  from 'data/ovt/arc.parquet' a where abs(a.lon - k.lon) < .5
  and abs(a.lat - k.lat) < .5 order by (a.lon - k.lon) ^ 2
  + (a.lat - k.lat) ^ 2 limit 1) country from k;
create table s as select id, lat, lon, split, "group"
from 'data/sites-v3.csv';
create table n as select id, lat, lon from k union all
select id, lat, lon from s;
create table e as select a.id a, b.id b from n a join n b
  on abs(a.lon - b.lon) < .2 and abs(a.lat - b.lat) < .1 and a.id != b.id
where st_distance_sphere(st_point(a.lon, a.lat), st_point(b.lon, b.lat))
  < 1.2e4;
create table cc as with recursive r(id, g) as (select id, id from n
  union select e.b, r.g from r join e on r.id = e.a)
select id, min(g) gid from r group by id;
create table gs as select cc.gid, min(s.split) os, min(s."group") og,
  bool_or(k.lon between -97.6 and -88.5 and k.lat between 27 and 31.2
  or ct.country in ('Mexico', 'Venezuela', 'Italy', 'Netherlands', 'Iran',
  'Qatar', 'Kazakhstan', 'India', 'Nigeria')) v
from cc left join s using (id) left join k using (id) left join ct using (id)
group by 1;
create table c as select k.*, ct.country, coalesce(os, if(v, 'val',
  'train')) split, coalesce(og, 'OVTG_' || cc.gid) "group"
from k join ct using (id) join cc using (id) join gs using (gid);
copy (select id, method, kind, hectares, lat, lon, complex, round(score, 2)
  score, split, wkt from c order by score desc, id)
to 'data/ovt/cand.csv';
copy (select id, method, kind, hectares, lat, lon, complex, score, split,
  "group", country, nb from c) to 'data/ovt/cand-meta.csv';
create table fa as select id, st_geomfromtext(wkt) g, lat, lon
from 'data/fac.csv' where id in (select id from s)
union all select id, g, lat, lon
from 'data/ovt/arc.parquet' where hectares >= 1;
copy (select c.id, b.wkt from c join c b on b.id != c.id
  and abs(b.lon - c.lon) < .05 and abs(b.lat - c.lat) < .03
  and st_dwithin(b.g, c.g, .004)
union all select c.id, st_astext(fa.g) from c join fa
  on abs(fa.lon - c.lon) < .05 and abs(fa.lat - c.lat) < .03
  and not st_equals(fa.g, c.g)) to 'data/ovt/near.csv';
select method, split, count(*), count(*) filter (hectares >= 50) ge50,
  count(*) filter (kind != 'industrial') kinded from c group by all
order by all;
