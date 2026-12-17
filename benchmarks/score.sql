create table a as select name area, "set", wy h, wx w
  from 'benchmarks/windows.csv';
create macro ok(r, c, h, w) as r >= 27 and c >= 27 and r < h - 27
  and c < w - 27;
create macro model(f) as regexp_extract(f, '([^/]*)-[a-z]+.parquet', 1);
create table s as select model(filename) model, prompts, "set", area, j,
    site, plant
  from read_parquet('benchmarks/pred/*.parquet', filename = true)
  join (select 'sources' prompts, area, j, r, c, site
    from 'benchmarks/ref/sources.parquet' union all
    select 'points', * from 'benchmarks/ref/points.parquet')
    using (prompts, area, j, r, c) join a using (area) where ok(r, c, h, w);
create table q as select area, i site, p, hectares, id, kind
  from 'benchmarks/ref/px.parquet' join 'benchmarks/ref/sites.parquet'
    using (area, i) join a using (area) where whole and hectares >= 10
  qualify 10 * countif(ok(p // w, p % w, h, w)) over (partition by area, i)
    >= 9 * count(*) over (partition by area, i) and ok(p // w, p % w, h, w);
create table m as select model(filename) model, prompts, area, j,
    y * w + unnest(range(x, b)) p
  from read_parquet('benchmarks/pred/runs/*.parquet', filename = true)
  join a using (area) where y >= 27 and y < h - 27;
delete from m using a where m.area = a.area
  and not (p % w >= 27 and p % w < w - 27);
create table i as select model, prompts, "set", area, site, j,
    coalesce(n, 0) / (qn + coalesce(mn, 0) - coalesce(n, 0)) iou
  from s join (select area, site, count(*) qn from q group by all)
    using (area, site)
  left join (select model, prompts, area, j, count(*) mn from m group by all)
    using (model, prompts, area, j)
  left join (select model, prompts, area, j, site, count(*) n
    from m join q using (area, p) group by all)
    using (model, prompts, area, j, site);
copy (select model, prompts, "set", area, site, id, kind, hectares,
    count(*) prompted, round(avg(iou), 4) iou
  from i join (select distinct area, site, id, kind, hectares from q)
    using (area, site) group by all order by all) to 'benchmarks/sites.csv';
copy (select model, prompts, "set", count(*) sites, round(avg(iou), 4) iou,
    countif(iou >= .5) half, countif(iou >= .7) good,
    round(avg(iou) filter (hectares < 200), 4) iou_small,
    round(avg(iou) filter (hectares >= 200), 4) iou_large,
    any_value(same) same, any_value(joined) joined,
    any_value(different) different, any_value(bad) bad
  from 'benchmarks/sites.csv' left join (select x.model, x.prompts, x."set",
      count(*) filter (x.site = y.site) same,
      count(*) filter (x.site = y.site and x.plant = y.plant) joined,
      count(*) filter (x.site <> y.site) different,
      count(*) filter (x.site <> y.site and x.plant = y.plant) bad
    from s x join s y using (model, prompts, area)
    where x.j > y.j and x.site >= 0 and y.site >= 0
      and x.prompts = 'sources' group by all)
    using (model, prompts, "set") group by all
  order by prompts desc, "set", model) to 'benchmarks/scores.csv';
