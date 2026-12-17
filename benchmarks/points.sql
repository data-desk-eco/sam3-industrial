copy (select area, i j, p // wx r, p % wx c, i site
  from (select *, p // wx >= 27 and p % wx >= 27 and p // wx < wy - 27
      and p % wx < wx - 27 ok
    from 'benchmarks/ref/px.parquet' join 'benchmarks/ref/sites.parquet'
      using (area, i) join (select name area, wx, wy
      from 'benchmarks/windows.csv')
      using (area)
    where whole and hectares >= 10)
  qualify 10 * countif(ok) over (partition by area, i) >= 9 * count(*)
    over (partition by area, i) and ok and row_number() over (
    partition by area, i, ok order by md5(area || i || '.' || p)) = 1
  order by area, i) to 'benchmarks/ref/points.parquet';
