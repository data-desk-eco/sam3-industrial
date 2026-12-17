load spatial;
set geometry_always_xy = true;
copy (select id, kind, sector, name, country, hectares, lat, lon, geometry g
from read_parquet('https://s3.WAW3-2.cloudferro.com/data-desk-archive/' ||
  'data-desk/facilities/data.parquet')
where hectares >= 1 and sector in ('oil_gas', 'chemical', 'power', 'steel',
  'cement') and kind not in ('well_pad', 'platform'))
to 'data/ovt/arc.parquet' (compression zstd);
select sector, count(*) from 'data/ovt/arc.parquet' group by 1;
