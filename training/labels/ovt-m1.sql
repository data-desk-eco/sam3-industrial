load spatial;
set geometry_always_xy = true;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table w as select st_transform(st_makeenvelope(x0 - 5e3,
  ytop - 10 * wy - 5e3, x0 + 10 * wx + 5e3, ytop + 5e3), crs, 'OGC:CRS84',
  true) g
from 'training/labels/ref/areas.csv'
union all select st_buffer(st_geomfromtext(wkt), .05)
from 'training/labels/ref/bulk.csv';
create table f as select st_geomfromtext(wkt) g from 'data/fac.csv';
create table c as select 'OVT_' || complex || '_' || row_number() over (
  partition by complex order by ha desc) id, complex, ha, built, nb bn, top,
  lumatch, fmatch, nfac, kind, names, st_geomfromtext(wkt) g
from read_csv('data/ovt/cells.csv') where ha >= 4 and (fmatch >= .5
  or lumatch >= .6 and built >= .01 and (nb <= 2 * ha or top >= .35));
create table c1 as select *, st_y(st_centroid(g)) lat, st_x(st_centroid(g))
  lon from c where not exists (from w where st_intersects(w.g, c.g))
  and not exists (from f where st_intersects(f.g, c.g) and st_area(
  st_intersection(f.g, c.g)) > .5 * least(st_area(f.g), st_area(c.g)));
create table nb as select a.id, count(*) n from c1 a join c1 b
  on a.complex = b.complex and a.id != b.id and st_dwithin(a.g, b.g, .001)
where st_distance(utm(a.g, a.lon, a.lat), utm(b.g, a.lon, a.lat)) < 60
group by 1;
copy (select id, 'road_cell' method, coalesce(kind, 'industrial') kind,
  ha hectares, lat, lon, complex, coalesce(n, 0) nb, built, bn, top, lumatch,
  fmatch, nfac,
  if(kind in ('refinery', 'lng_terminal', 'chemical_plant', 'oil_terminal',
  'processing_plant', 'oil_gas_facility', 'gas_storage', 'gas_terminal',
  'field_station'), 3, if(kind is null, 1, 2)) + (ha >= 50)::int
  + (coalesce(n, 0) >= 2)::int + 2 * (fmatch >= .5)::int
  + least(built * 5, 1) score, names,
  st_astext(g) wkt from c1 left join nb using (id))
to 'data/ovt/m1.parquet' (compression zstd);
select count(*), count(*) filter (nb > 0) nb,
  count(*) filter (kind != 'industrial') kind,
  count(*) filter (hectares >= 50) ge50 from 'data/ovt/m1.parquet';
