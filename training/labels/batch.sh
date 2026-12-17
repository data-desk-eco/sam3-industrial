#!/bin/sh
cd "$(dirname "$0")/../.." && rm -f data/judge/$1-*.csv
duckdb -csv -c "select 1 + (row_number() over (order by
  hash(id || '$1')) - 1) % ceil(count(*) over () / ${PER:-130})::int b, id,
  kind, hectares, tier, (select count(*) from '${FLC:-data/flares.csv}' l
  where l.id = f.id) flares,
  '$PWD/${3:-data/judge}/' || id || '.jpg' sheet
from '${FACB:-data/fac.csv}' f where $2 order by hash(id || '$1')" |
awk -F, -v s=$1 'NR == 1 { sub(/^b,/, ""); h = $0; next }
  { f = sprintf("data/judge/%s-%02d.csv", s, $1)
  if (!(f in o)) print h > f; o[f]; sub(/^[0-9]+,/, ""); print > f }'
