create table e as select id, placed_at
from read_parquet('https://s3.WAW3-2.cloudferro.com/data-desk-archive/'
  || 'data-desk/source/facility_detections.parquet')
where kind = 'flare' and placed_at like 'S2:%';
create table j as select k.id, coalesce(e.placed_at, k.detection) detection,
  v.filename, list_contains(string_split(v.ok, ' '), k.n::varchar) ok
from 'data/judge/flares.csv' k
join read_csv('data/judge/out/[CD]-*.csv', filename = true,
  all_varchar = true) v on v.id = k.id and regexp_matches(v.filename, '/[CD]-')
left join e on e.id = k.detection;
create table cd as select id, detection, count(*) filter (ok) = 2 ok,
  count(*) = 2 seen from j group by all;
copy (select f.*, coalesce(cd.ok, false) cdok, cd.seen is not null cdseen
  from 'data/flares.csv' f left join cd using (id, detection)
  order by all) to 'data/flares.csv';
copy (select * exclude (cdok, cdseen) from 'data/flares.csv'
  where not sure and not cdseen) to 'data/judge/x/candidates.csv';
select sure, cdseen, cdok, count(*) from 'data/flares.csv'
group by all order by all;
