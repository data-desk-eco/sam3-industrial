load spatial;
set s3_region = 'us-west-2';
set geometry_always_xy = true;
copy (select id, class, names.primary name, source_tags['industrial'] ind,
  source_tags['product'] product, source_tags['operator'] operator,
  geometry g, st_area_spheroid(geometry) / 1e4 ha
from read_parquet('s3://overturemaps-us-west-2/release/2026-12-16.0/' ||
  'theme=base/type=land_use/*')
where class in ('industrial', 'works') and (bbox.xmax - bbox.xmin)
  * (bbox.ymax - bbox.ymin) > 1e-6 and ha >= 2)
to 'data/ovt/lu.parquet' (compression zstd);
select class, count(*), sum(ha) from 'data/ovt/lu.parquet' group by 1;
