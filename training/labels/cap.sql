create table p0 as select m.id parent, m.hectares, m.kind,
  (select count(*) from 'data/near.csv' n where n.id = m.id) dens
from 'data/multi.csv' m;
create table p as select *, row_number() over (order by
  hectares >= 200 desc, dens desc, kind in ('lng_terminal', 'refinery') desc,
  hectares desc) r from p0;
create table c as select s.* exclude (pr), p.r, count(*) over (
  order by p.r, s.id) n from 'data/pieces.csv' s join p using (parent);
copy (select * exclude (r, n), n pr from c
  where r <= (select max(r) from c where n <= 1400) order by n)
to 'data/pieces-cap.csv';
select count(*) pieces, count(distinct parent) parents
from 'data/pieces-cap.csv';
