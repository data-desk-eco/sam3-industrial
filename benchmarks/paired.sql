create table d as select prompts, "set", area, site, a.iou - b.iou x
  from (from 'benchmarks/sites.csv' where model = 'e3500') a
  join (from 'benchmarks/sites.csv' where model = 'sam2.1') b
    using (prompts, "set", area, site);
create table n as select prompts, "set", count(*) n, list(x) l,
    round(avg(x), 3) mean, countif(x > .05) better, countif(x < -.05) worse
  from d group by all;
copy (select prompts, "set", n sites, mean, better, worse,
    round(quantile_cont(m, .025), 3) low, round(quantile_cont(m, .975), 3) high
  from (select prompts, "set", n, mean, better, worse, k,
      avg(l[1 + (hash(k, i) % n)::int]) m
    from n, range(4000) t(k), range(n) u(i) group by all)
  group by all order by prompts desc, "set") to 'benchmarks/paired.csv';
