load spatial;
set geometry_always_xy = true;
create macro lo(x, z) as x / (256 * 2 ^ z) * 360 - 180;
create macro la(y, z) as
  degrees(atan(sinh(pi() * (1 - 2 * y / (256 * 2 ^ z)))));
create table x as select st_transform(st_makeenvelope(x0, ytop - 10 * wy,
  x0 + 10 * wx, ytop), crs, 'OGC:CRS84', true) g
from 'training/labels/ref/areas.csv'
union all select st_geomfromtext(wkt) from 'training/labels/ref/bulk.csv';
create table c as select c.*, split, (id, k) not in (select (id, k)
  from 'data/chips.csv') new, st_makeenvelope(lo(x0, z), la(y0 + h, z),
  lo(x0 + c.w, z), la(y0, z)) g
from 'data/chips-all.csv' c join (select id, split
  from 'data/sites.csv') using (id);
create table s0 as select id, k from c where new and (exists (from x
  where st_intersects(x.g, c.g)) or exists (from c o where o.split !=
  c.split and st_intersects(o.g, c.g)));
create table s as select distinct c.id, c.k from c join s0 on c.id = s0.id
  and c.k >= s0.k;
copy (from s order by all) to 'data/skipped-levels.csv';
copy (select * exclude (split, new, g) from c where (id, k) not in (from s)
  order by id, k) to 'data/chips-v2.csv';
select k, count(*) from 'data/chips-v2.csv' group by 1 order by 1;
select count(*) skipped from s;
