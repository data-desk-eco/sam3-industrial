copy (select id, null archive_id, kind, 'ovt' tier, round(hectares, 1)
  hectares, lat, lon, row_number() over (order by score desc) pr, wkt
  from 'data/ovt/cand.csv') to 'data/ovt-fac.csv';
