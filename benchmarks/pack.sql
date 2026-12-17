create macro area(f) as regexp_extract(f, 'PROMPTS-([a-z]+)(-runs)?.csv', 1);
copy (select 'PROMPTS' prompts, area(filename) area, j, r, c, plant, score
  from read_csv('data/pred/LABEL/PROMPTS-*.csv', filename = true,
    union_by_name = true) where filename not like '%-runs.csv'
  order by area, j) to 'benchmarks/pred/LABEL-PROMPTS.parquet';
copy (select 'PROMPTS' prompts, area(filename) area, j, y, x, b
  from read_csv('data/pred/LABEL/PROMPTS-*-runs.csv', filename = true,
    columns = {j: 'int', y: 'int', x: 'int', b: 'int'}, header = true)
  order by area, j, y, x) to 'benchmarks/pred/runs/LABEL-PROMPTS.parquet';
