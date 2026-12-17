create table r as from read_csv('VAL.csv', types = {detection: varchar,
  region: varchar, iou: double});
create table v as select *, case when hectares < 50 then '1 <50'
    when hectares < 200 then '2 50-200' when hectares < 1000
    then '3 200-1000' else '4 >1000' end size,
    if(source = 'synthetic', 'synthetic', 'real') kind
  from r where source != 'none';
insert into v select * replace ('all' as kind) from v;
create table d as from (
  select *, 'all' dim, 'all' val from v union all
  select *, 'source', source from v union all
  select *, 'region', region from v union all
  select *, 'size', size from v union all
  select *, 'neighbours', neighbours::varchar from v union all
  select *, 'exterior', exterior::varchar from v union all
  select *, 'level', k::varchar from v union all
  select *, 'wider', (k > fit)::varchar from v union all
  select *, 'fit', fit::varchar from v);
create table s as select ckpt, kind, dim, val, count(*) sites,
    sum(n) prompts, round(avg(x), 4) iou, sum(b) with_neighbours,
    sum(j) joins, round(sum(j) / nullif(sum(b), 0), 4) join_rate,
    sum(e) edge
  from (select ckpt, kind, dim, val, id, avg(iou) x, count(*) n,
      sum(neighbours) b, sum(joined) j, sum(edge) e from d group by all)
  group by all;
copy (from s order by kind, dim, val, ckpt) to 'VAL-summary.csv';
copy (select ckpt, sites, prompts, iou, join_rate, joins, with_neighbours,
    coalesce(join_rate, 0) <= .05 ok,
    row_number() over (order by ok desc, iou desc) = 1 and ok selected
  from s where kind = 'all' and dim = 'all'
  order by ok desc, iou desc) to 'VAL-choice.csv';
create table g as select *, if(source = 'none', 'negative',
    if(source = 'synthetic', 'synthetic', 'real')) kind from r;
insert into g select * replace ('positive' as kind) from g
  where kind != 'negative';
copy (select ckpt, kind, count(*) prompts, round(avg((score < .17)::int), 4)
    score_17, round(avg((score < .5)::int), 4) score_50,
    round(avg((area < 1)::int), 4) area_1, round(avg(area), 2) mean_ha
  from g group by all order by all) to 'VAL-gates.csv';
