load spatial;
set geometry_always_xy = true;
create macro utm(g, lon, lat) as st_transform(g, 'EPSG:4326',
  'EPSG:' || (32601 + 100 * (lat < 0)::int + ((lon + 180) // 6)::int));
create table k as select 'OVT_' || left(replace(p.id, '-', ''), 12) id,
  p.* exclude (id), geo.* exclude (id), st_geomfromtext(wkt) g,
  st_y(st_centroid(st_geomfromtext(wkt))) lat,
  st_x(st_centroid(st_geomfromtext(wkt))) lon
from 'data/ovt/m2pre.parquet' p join 'data/ovt/geo.csv' geo
  using (id)
where "cross" = 0 and edge >= .5 and (nbld >= 2 and built >= .01 or nfac > 0);
create table o as select id, g, lat, lon from k union all
select id, st_geomfromtext(wkt), lat, lon from 'data/ovt/m1.parquet'
union all select id, st_geomfromtext(wkt), lat, lon from 'data/fac.csv'
where id in (select id from 'data/sites-v3.csv');
create table nb as select k.id, count(*) n from k join o
  on o.id != k.id and abs(o.lon - k.lon) < .1 and abs(o.lat - k.lat) < .06
  and st_dwithin(o.g, k.g, .005)
where st_distance(utm(o.g, k.lon, k.lat), utm(k.g, k.lon, k.lat)) < 300
group by 1;
create table cx as from 'data/ovt/cx.csv';
copy (select id, 'landuse' method, coalesce(kind, 'industrial') kind,
  ha hectares, lat, lon, coalesce((select complex from cx
  where abs(cx.lon - k.lon) < .06 and abs(cx.lat - k.lat) < .05
  order by (cx.lon - k.lon) ^ 2 + (cx.lat - k.lat) ^ 2 limit 1), '') complex,
  coalesce(n, 0) nb, built, nbld bn, fmatch, nfac,
  if(kind in ('refinery', 'lng_terminal', 'chemical_plant', 'oil_terminal',
  'processing_plant', 'oil_gas_facility', 'gas_storage', 'gas_terminal'), 3,
  if(kind is null, 1, 2)) + (ha >= 50)::int + (coalesce(n, 0) > 0)::int
  + 2 * (fmatch >= .5)::int + edge + least(built * 5, 1) score, names, wkt
from k left join nb using (id)) to 'data/ovt/m2.parquet'
(compression zstd);
select kind, count(*) n, count(*) filter (hectares >= 50) ge50,
  count(*) filter (nb > 0) adj from 'data/ovt/m2.parquet'
group by rollup (kind) order by n desc;
