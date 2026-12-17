P = e3500 b3500 sam2.1 sam3

benchmarks/scores.csv: benchmarks/score.sql \
  $(wildcard benchmarks/pred/*.parquet)
	duckdb -bail -f $<

pack:
	for m in $(P); do for k in sources points; do \
	  sed "s/LABEL/$$m/g;s/PROMPTS/$$k/g" benchmarks/pack.sql | duckdb -bail; \
	done; done

benchmarks/ref/points.parquet: benchmarks/points.sql benchmarks/ref/px.parquet
	duckdb -bail -f $<

benchmarks/paired.csv: benchmarks/paired.sql benchmarks/scores.csv
	duckdb -bail -f $<

benchmarks/blind.jpg: benchmarks/scores.csv
	benchmarks/sheet.py $@ blind sources
