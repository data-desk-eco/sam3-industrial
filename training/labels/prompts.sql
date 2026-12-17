create macro a(t) as
  'https://s3.WAW3-2.cloudferro.com/data-desk-archive/' || t;
create table e as select id, placed_at
from read_parquet(a('data-desk/source/facility_detections.parquet'))
where kind = 'flare' and placed_at like 'S2:%';
create table s2 as select 'S2:' || id detection, lon, lat,
  list_contains(flags, 'likely_glint') glint
from read_parquet(a('data-desk/flares/data.parquet'))
where provider = 'data-desk';
create table d as select placed_at detection, any_value(lon) lon,
  any_value(lat) lat, 'S2' source, false glint
from read_parquet(a('data-desk/source/facility_detections.parquet'))
where kind = 'flare' and placed_at like 'S2:%'
  and placed_at not in (select detection from s2) group by 1
union all select detection, lon, lat, 'S2', glint from s2
union all select id, lon, lat, if(satellite = 'S2A', 'S2', satellite), false
from read_parquet([a('carbon-mapper/detections/data.parquet'),
  a('imeo/detections/data.parquet'), a('data-desk/detections/data.parquet')],
  union_by_name = true)
where kind = 'plume' and satellite in ('Tanager',
  'Global Airborne Observatory', 'AVIRIS-NG', 'AVIRIS-3', 'S2', 'S2A', 'L8',
  'EnMAP', 'PRISMA')
union all select id, lon, lat, 'OSM', false
from 'data/infra-flares.parquet' where provider = 'osm';
