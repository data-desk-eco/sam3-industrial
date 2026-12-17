load spatial;
create table v as select id, verdict, reason, ok, bad, conf,
  regexp_extract(filename, '([A-D])-\d+\.csv$', 1) pass
from read_csv('data/judge/out/[ABCD]-*.csv', filename = true,
  all_varchar = true);
create table f as select *, list_max(list_transform(st_dump(st_geomfromtext(
  wkt)), lambda x: st_area(x.geom))) / st_area(st_geomfromtext(wkt)) big
from 'data/fac.csv';
create table r as select f.id, f.tier, coalesce(string_agg(v.pass || ':'
  || v.verdict, ' ' order by v.pass), '') verdict, string_agg(v.reason, ' '
  order by v.pass) reason, string_agg(v.conf, ' ' order by v.pass) conf,
  big >= .9 and count(v.id) filter (verdict = 'accept') = len(any_value(n))
  pass
from (select *, case tier when 'new2' then ['C', 'D'] when 'new'
  then ['A', 'B'] else ['A'] end n from f) f
left join v on v.id = f.id and list_contains(n, v.pass)
group by f.id, f.tier, big;
copy (select id, pass::int pass, verdict, reason, conf from r order by id)
to 'data/verdicts.csv';
select tier, count(*), count(*) filter (pass) from r group by 1 order by 1;
