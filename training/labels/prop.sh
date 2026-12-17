#!/bin/sh
cd "$(dirname "$0")/../.." && E=data && P=${1:-$E/prop/pieces.csv}
duckdb -c "load spatial;
copy (select p.id, m.archive_id, m.kind, 'prop' tier, p.hectares,
  st_y(st_centroid(st_geomfromtext(p.wkt))) lat,
  st_x(st_centroid(st_geomfromtext(p.wkt))) lon,
  row_number() over (order by p.n_prompts >= 2 desc, p.score desc) pr,
  p.wkt, p.parent, m.wkt pwkt, p.n_prompts, p.score
from '$P' p join (select id, archive_id, kind, wkt from '$E/multi.csv') m
  on m.id = p.parent) to '$E/prop.csv';
copy (select a.id, b.wkt from '$E/prop.csv' a join '$E/prop.csv' b
  on a.parent = b.parent and a.id != b.id
  union all select a.id, n.wkt from '$E/prop.csv' a
  join '$E/near.csv' n on n.id = a.parent) to '$E/near-prop.csv'"
sed "s|data/pieces-cap.csv|$E/prop.csv|; s|data/flares-split.csv|\
$E/flares-prop.csv|g" training/labels/flares-split.sql | duckdb > /dev/null
FAC=$E/prop.csv NEAR=$E/near-prop.csv IDS=$E/prop.csv J=$E/judge/p2 \
  FL=$E/flares-prop.csv X=2.2 MN=800 uv run -q --with \
  requests,pillow,shapely,duckdb python training/labels/sheet.py
export FACB=$E/prop.csv FLC=$E/flares-prop.csv PER=120
./training/labels/batch.sh P2 "n_prompts >= 2" $E/judge/p2
./training/labels/batch.sh Q2 "n_prompts >= 2" $E/judge/p2
./training/labels/batch.sh P3 "n_prompts < 2" $E/judge/p2
./training/labels/batch.sh Q3 "n_prompts < 2" $E/judge/p2
FAC=$E/prop.csv NEAR=$E/near-prop.csv IDS=$E/prop.csv FL=$E/flares-prop.csv \
  LEVELS=chips-prop.csv uv run -q --with requests,pillow,shapely,duckdb,numpy \
  sh -c 'python training/labels/cut.py tiles &&
    python training/labels/cut.py cut'
