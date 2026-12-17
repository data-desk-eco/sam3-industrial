load spatial;
set geometry_always_xy = true;
create macro lo(x, z) as x / (256 * 2 ^ z) * 360 - 180;
create macro la(y, z) as
  degrees(atan(sinh(pi() * (1 - 2 * y / (256 * 2 ^ z)))));
create macro env(x0, y0, w, h, z) as st_makeenvelope(lo(x0, z),
  la(y0 + h, z), lo(x0 + w, z), la(y0, z));
create table x as select st_transform(st_makeenvelope(x0, ytop - 10 * wy,
  x0 + 10 * wx, ytop), crs, 'OGC:CRS84', true) g
from 'training/labels/ref/areas.csv'
union all select st_geomfromtext(wkt) from 'training/labels/ref/bulk.csv';
create table m as from 'data/ovt/cand-meta.csv';
create table c as select distinct c.*, split, env(x0, y0, c.w, h, z) g
from 'data/ovt/chips.csv' c join m using (id);
create table co as select split, env(x0, y0, c.w, h, z) g
from 'data/chips-v3.csv' c join 'data/sites-v3.csv' using (id);
create table bad as select id, k from c where exists (from x
  where st_intersects(x.g, c.g)) or exists (from co where co.split
  != c.split and st_intersects(co.g, c.g)) or exists (from c o
  where o.split != c.split and st_intersects(o.g, c.g));
create table ok as from c where not exists (from bad
  where bad.id = c.id and bad.k <= c.k);
copy (select * exclude (split, g) from ok order by id, k)
to 'data/ovt/chips-v3.csv';
copy (select id, kind, if(method = 'road_cell', 'ovt1', 'ovt2') tier,
  hectares, lat, lon, if(lon between -97.6 and -88.5 and lat between 27
  and 31.2, 'US Gulf coast', if(country = 'United States', 'US other',
  country)) region, split, "group", nb neighbours, 0 flares, 1 w
from m where id in (select id from ok) order by id)
to 'data/ovt/sites-v3.csv';
copy (select '' id, 0 k, '' detection, 0 y, 0 x, 0 exterior, 0 fits,
  '' source where false) to 'data/ovt/points-v3.csv';
select split, count(distinct id) sites, count(*) levels
from ok group by 1;
select count(*) bad from bad;
