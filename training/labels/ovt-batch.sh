#!/bin/sh
cd "$(dirname "$0")/../.." && duckdb -csv -c "select s, 1 + (row_number() over
  (partition by s order by hash(id || s)) - 1) // ${PER:-120} b, id, kind,
  hectares, if(method = 'road_cell', 'ovt1', 'ovt2') tier, 0 flares,
  '$PWD/data/ovt/judge/' || id || '.jpg' sheet
from 'data/ovt/cand.csv', (values ('M'), ('N')) t(s) where $1
order by s, b, hash(id || s)" |
awk -F, -v o=${2:-0} 'NR == 1 { sub(/^s,b,/, ""); h = $0; next }
  { f = sprintf("data/ovt/judge/%s-%02d.csv", $1, $2 + o)
  if (!(f in x)) print h > f; x[f]; sub(/^[MN],[0-9]+,/, ""); print > f }'
