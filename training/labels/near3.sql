load spatial;
create table q as select id, archive_id, lat, lon, st_geomfromtext(wkt) g
from 'data/fac.csv' where id not in (select id from 'data/near.csv');
create table c as select id, geometry g from read_parquet(
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/data-desk/'
  || 'facilities/data.parquet') where hectares >= 1;
copy (from 'data/near.csv' union all select q.id, st_astext(c.g) wkt
  from q join c on st_xmax(c.g) > q.lon - .05 and st_xmin(c.g) < q.lon + .05
  and st_ymax(c.g) > q.lat - .03 and st_ymin(c.g) < q.lat + .03
  and c.id != q.archive_id where not st_equals(c.g, q.g))
to 'data/near-v3.csv';
