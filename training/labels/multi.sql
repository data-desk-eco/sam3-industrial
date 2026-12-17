create table v as select id, verdict, reason
from read_csv('data/judge/out/*.csv', all_varchar = true);
create table f as from 'data/fac.csv'
where id not in (select id from 'data/sites-v3.csv');
create table p as select f.*, list(distinct v.reason) reasons from f
join v using (id) where v.verdict = 'reject' group by all
having list_contains(list(v.reason), 'multi')
  or list_contains(list(v.reason), 'unclear') and hectares >= 200
  or hectares >= 1000 and not list_contains(list(v.reason), 'nosite');
copy (select * exclude (reasons), array_to_string(reasons, ' ') reasons
  from p order by hectares desc) to 'data/multi.csv';
select kind, count(*) n, count(*) filter (hectares < 50) lt50,
  count(*) filter (hectares >= 50 and hectares < 200) m,
  count(*) filter (hectares >= 200 and hectares < 1000) l,
  count(*) filter (hectares >= 1000) xl from p group by rollup (kind)
order by n desc;
