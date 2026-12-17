load spatial;
set geometry_always_xy = true;
create macro lo(x, z) as x / (256 * 2 ^ z) * 360 - 180;
create macro la(y, z) as
  degrees(atan(sinh(pi() * (1 - 2 * y / (256 * 2 ^ z)))));
create table g as from 'data/geom-v5.csv' union all
  from (select id, wkt from 'data/prop.csv')
  anti join 'data/geom-v5.csv' using (id);
copy (select id, kind, tier, split, region, hectares, lat, lon, neighbours,
    flares, st_geomfromtext(wkt) geometry
  from 'data/v5-trained/sites.csv' join g using (id) order by id)
to 'training/labels.parquet' (compression zstd);
copy (select id, detection, source, exterior::boolean exterior,
    round(la(y0 + y + .5, z), 6) lat, round(lo(x0 + x + .5, z), 6) lon
  from (select distinct * from 'data/v5-trained/points.csv')
  join (select distinct * from 'data/v5-trained/chips.csv') using (id, k)
  qualify k = min(k) over (partition by id, detection) order by all)
to 'training/points.parquet' (compression zstd);
copy (select id, lat, lon, split, class
  from 'data/v5-trained/neg/sites.csv'
  join (select id, class from 'data/neg/clean.csv') using (id) order by id)
to 'training/negatives.parquet' (compression zstd);
