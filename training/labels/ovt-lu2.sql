load spatial;
set geometry_always_xy = true;
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g
from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table f as select st_geomfromtext(wkt) g from 'data/fac.csv';
create table l as select id, class, name, ind, product, operator, ha,
  st_makevalid(g) g from 'data/ovt/lu.parquet' where ha >= 2;
create table l5 as select *, st_xmin(g) x0, st_xmax(g) x1, st_ymin(g) y0,
  st_ymax(g) y1 from l where ha between 5 and 3000;
create table lp as select id, ha, st_pointonsurface(g) p from l;
create table nest as select a.id, sum(b.ha) inner_ha from l5 a join lp b
  on st_contains(a.g, b.p) where b.id != a.id and b.ha < a.ha group by 1;
create table pt as select l5.id, max(st_area(p.g)) / st_area(l5.g) big
from l5, unnest(st_dump(l5.g)) p(g) group by 1;
create table x as select l5.id from l5 join w on st_intersects(w.g, l5.g)
union select l5.id from l5 join f on st_intersects(f.g, l5.g)
where st_area(st_intersection(f.g, l5.g)) > .5 * least(st_area(f.g),
  st_area(l5.g));
create table k as select l5.*, coalesce(inner_ha, 0) / ha nested, big,
  4 * pi() * st_area(g) / st_perimeter(g) ^ 2 pp
from l5 join pt using (id) left join nest using (id)
where big >= .9 and coalesce(inner_ha, 0) < .3 * ha
  and 4 * pi() * st_area(g) / st_perimeter(g) ^ 2 >= .12
  and id not in (from x);
create table ak as select k.id, arg_max(a.kind, st_area(st_intersection(
  a.g, k.g))) akind, max(st_area(st_intersection(a.g, k.g))
  / st_area(k.g)) ashare, count(*) nfac
from k join 'data/ovt/arc.parquet' a on st_intersects(a.g, k.g)
group by 1;
copy (select k.* exclude (g, x0, x1, y0, y1), akind, ashare,
  coalesce(nfac, 0) nfac, st_y(st_centroid(g)) lat, st_x(st_centroid(g)) lon,
  st_astext(g) wkt from k left join ak using (id))
to 'data/ovt/lu2.parquet' (compression zstd);
select count(*), count(akind), count(*) filter (ha >= 50)
from 'data/ovt/lu2.parquet';
