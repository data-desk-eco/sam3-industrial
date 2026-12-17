load spatial;
create table a as select a.*, s "set" from 'CHRONOSEG/areas.csv' a join (
  select column0 name, regexp_extract(filename, '([a-z]+)$', 1) s
  from read_csv(['CHRONOSEG/test/nearby', 'CHRONOSEG/test/patches',
    'CHRONOSEG/test/other', 'CHRONOSEG/test/reserve', 'CHRONOSEG/test/blind'],
    delim = ' ', header = false, filename = true, null_padding = true))
  using (name);
copy (select name, if("set" in ('reserve', 'blind'), "set", 'development')
  "set", crs, x0, ytop, wx, wy, clat, clon from a order by 2, 1)
  to 'benchmarks/windows.csv';
create macro area(f) as regexp_extract(f, 'ref/(.*)/', 1);
create macro ref(t) as table select area(filename) area, * exclude (filename)
  from read_parquet('CHRONOSEG/ref/*/' || t || '.parquet', filename = true)
  where area(filename) in (select name from a);
copy (from ref('sites') order by area, i) to 'benchmarks/ref/sites.parquet';
copy (from ref('px') order by area, i, p) to 'benchmarks/ref/px.parquet';
copy (select area, j, r, c, site, dates, n, max_b12, via, hot
  from ref('sources') order by area, j) to 'benchmarks/ref/sources.parquet';
