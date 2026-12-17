create table s as select *, case when hectares < 10 then 'a <10'
  when hectares < 50 then 'b 10-50' when hectares < 200 then 'c 50-200'
  when hectares < 1000 then 'd 200-1000' else 'e 1000+' end size
from 'data/sites.csv';
create table p as select * from 'data/points.csv' where k = 0;
copy (
  select split, 'region' what, region value, count(*) sites, null points
  from s group by all
  union all select split, 'size', size, count(*), null from s group by all
  union all select split, 'tier', tier, count(*), null from s group by all
  union all select split, 'neighbours', if(neighbours > 0, 'yes', 'no'),
    count(*), null from s group by all
  union all select split, 'prompted', if(flares > 0, 'yes', 'no'), count(*),
    null from s group by all
  union all select split, 'position', if(exterior = 1, 'exterior', 'inside'),
    count(distinct id), count(*) from p join s using (id) group by all
  union all select split, 'source', source, count(distinct id), count(*)
    from p join s using (id) group by all
  union all select split, 'level', 'k' || k, count(*), null
    from 'data/chips-v2.csv' join s using (id) group by all
  order by all) to 'data/counts.csv';
select * exclude (what) from 'data/counts.csv' where what != 'region';
