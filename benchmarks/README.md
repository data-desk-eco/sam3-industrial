# Benchmarks

Every figure here comes from [scores.csv](scores.csv), which `make
benchmarks/scores.csv` builds from the [saved masks](pred/) with DuckDB.
[sites.csv](sites.csv) has the score of each site and
[paired.csv](paired.csv) the comparison with SAM 2.1.

## Blind areas

We chose 12 areas of 8 km by a query, with no imagery inspected, and kept
every model away from them until 17 December 2026. No training outline lies
within 5 km. The protocol at the end of this page was committed before the
run, and each model drew once.

A score is a mean over reference sites of the intersection over union (IoU)
between the model's outline and the reference. Flare prompts are Sentinel-2
flare clusters, which is the deployment case. Interior points are one point
inside each reference outline.

| Model | Flare prompts | At 0.5 | At 0.7 | Interior points | At 0.5 | At 0.7 |
|---|---:|---:|---:|---:|---:|---:|
| Run E, step 3,500 (released) | 0.656 | 12 | 10 | 0.545 | 40 | 31 |
| Run B, step 3,500 | 0.656 | 12 | 9 | 0.555 | 42 | 31 |
| SAM 2.1 `sam2.1-large-osm-e1` | 0.664 | 11 | 9 | 0.542 | 40 | 30 |
| Stock `facebook/sam3` | 0.282 | 3 | 0 | 0.352 | 23 | 9 |
| Sites | 17 | | | 74 | | |

The released model minus SAM 2.1 is −0.008 at flare prompts (95% bootstrap
interval −0.086 to 0.091) and 0.003 at interior points (−0.057 to 0.062).

| Flare prompts | Under 200 ha, 11 sites | 200 ha or more, 6 sites |
|---|---:|---:|
| Run E, step 3,500 | 0.736 | 0.509 |
| Run B, step 3,500 | 0.728 | 0.523 |
| SAM 2.1 | 0.711 | 0.576 |
| Stock SAM 3 | 0.342 | 0.172 |

No fine-tuned model joined two flare prompts of different sites (0 of 47
pairs), and each joined 9 of the 10 pairs inside one site.

The sample is small. Only 10 of the 12 areas hold a flare inside a reference
outline, and 17 sites give an interval of about ±0.09. The reference is the
Data Desk catalogue and OpenStreetMap, which do not always follow the
one-block convention of the training labels. At Lemont, Binzhou and Dushanzi
the [sheet](blind.jpg) shows a reference that takes a different parcel from
the one the released model drew. The training set of the SAM 2.1 model is not
recorded here, and it can include outlines in these areas.

## Reserve and development areas

These areas are not a test of the released model. We chose run E and its
step on the 12 reserve areas, and its training set includes outlines in and
around the 29 development areas.

| Flare prompts | Development, 72 sites | Joins | Reserve, 31 sites | Joins |
|---|---:|---:|---:|---:|
| Run E, step 3,500 | 0.682 | 0 | 0.703 | 16 |
| Run B, step 3,500 | 0.653 | 0 | 0.683 | 19 |
| SAM 2.1 | 0.672 | 12 | 0.660 | 10 |
| Stock SAM 3 | 0.306 | 209 | 0.309 | 8 |

A join is a pair of flare prompts at different sites that two masks put in
one plant, of 1,473 pairs on development and 350 on reserve. Most reserve
joins are at Jubail and Yanbu, where some reference outlines divide one
fenced block by operator.

| Interior points | Development, 232 sites | Reserve, 80 sites |
|---|---:|---:|
| Run E, step 3,500 | 0.620 | 0.641 |
| Run B, step 3,500 | 0.544 | 0.625 |
| SAM 2.1 | 0.616 | 0.647 |
| Stock SAM 3 | 0.348 | 0.466 |

At flare prompts on reserve, the released model minus SAM 2.1 is 0.043, with
an interval from −0.042 to 0.135. We scored 8 checkpoints of runs E and F on
those areas, and 0.703 was the highest.

The masks were drawn again for this table on 17 December. The scores of 16
December, from the training session, differ by 0.007 at most, and the join
counts are the same.

## A run on the archive's flare clusters

We drew at the 1,743 Sentinel-2 flare clusters of the Data Desk archive
(`data-desk/flares`) that have a persistence of 0.1 or more. The run took
six minutes on one RTX 4090. [s2.parquet](s2.parquet) has a row for each
cluster.

| Outcome | Clusters | Median area |
|---|---:|---:|
| Candidate | 1,572 | 5.9 ha |
| Clipped at the widest view | 15 | 4,282 ha |
| Abstained | 156 | |

Nobody has reviewed these outlines. 387 are under 1 ha, which is the size of
a flare pit or a well pad and not of a plant. 455 share more than half of
their area with the outline of another cluster. 1,264 candidates have a
score of 0.5 or more. The archive marks 1,257 of the 1,743 clusters as
likely sun glint, and the run did not exclude them.

### The archive's judge on a sample

The Data Desk archive accepts a model's outline only after its
contact-sheet judge, Claude Opus 5.5 on nine outlines at a time. We gave
it 90 of these outlines, 18 from each of five size bands in hash order
([judge.csv](judge.csv)). It accepted 24. None of the 32 with a score
under 0.5 passed, none of the 18 under 1 ha, and none of the 18 over
1,000 ha, which are mostly open sea at offshore flares.

The judge's rule asked for a whole plant, and it called ten outlines
`too_small`. We read those ten on the imagery. Four are whole fenced
blocks of a larger complex, which is the convention of the training
labels. Four cut across a plant, and two are unclear. We rewrote the rule
to the block convention and the judge's task to two questions: what is the
ground inside the line, and does each side lie on a line on the ground. In
two runs it then accepted 28 and 29 of the 90, with 5 and 4 `too_small`,
and the runs agreed on 89 outlines. The rewritten rule is not yet in use
on the archive's server.

The archive table then applies fixed rules before a judge sees an outline.
It drops scores under 0.5, clipped masks and outlines under 1 ha, folds an
outline into one of a higher score that shares more than half of it,
smooths each edge and removes the overlaps. Of the 1,743 clusters, 615
candidates remain. The rewritten judge saw 63 of them, 21 from each size
band ([judge-candidates.csv](judge-candidates.csv)).

| Area | Candidates | Judged | Accepted | Too small | Too large | Not a facility |
|---|---:|---:|---:|---:|---:|---:|
| 1 to 10 ha | 367 | 21 | 8 | 1 | 0 | 11 |
| 10 to 100 ha | 198 | 21 | 12 | 1 | 2 | 6 |
| 100 ha or more | 50 | 21 | 13 | 4 | 3 | 1 |

One outline of 1 to 10 ha was `wrong_place`. At these rates the judge
would accept about 280 of the 615 candidates.

## Reproduce

```sh
make benchmarks/scores.csv benchmarks/paired.csv benchmarks/blind.jpg
```

To draw the masks again, a GPU with 24 GB is enough. The four models took 15
minutes on one RTX 4090, which cost about $0.30 with the archive run.

```sh
export TOKEN=1 RULE=0 MIN=0 PROMPTS=sources
W=$(grep ,blind, benchmarks/windows.csv | cut -d, -f1)
SAM=. benchmarks/predict.py e3500 $W
benchmarks/predict.py sam3 $W
SAM2=data/weights/sam2.1-large-osm-e1 benchmarks/predict.py sam2.1 $W
make pack benchmarks/scores.csv
```

The weights of run B and of the SAM 2.1 model are not in this repository.

[predict.py](predict.py) keeps the Esri tiles in `data/tiles`. Esri replaces
its imagery over time, so a later run can differ. [ref.sql](ref.sql) built
the references from the chronoseg repository, which made the flare clusters
from Sentinel-2.

## Blind protocol

This section was committed on 17 December 2026, before any model drew on a
blind window.

- **Windows.** The 12 windows of 8 km that `set = 'blind'` marks in
  [windows.csv](windows.csv). A query chose them on 16 December from the
  Data Desk facility catalogue, one for each cell of 15 degrees, with no
  imagery inspected. No training outline or negative chip lies within 5 km
  of a blind or reserve window.
- **Reference.** Catalogue and OpenStreetMap outlines of 10 ha or more that
  lie whole in the window, with 90% of their area more than 270 m from its
  edge ([ref/sites.parquet](ref/sites.parquet)).
- **Flare prompts.** Each Sentinel-2 flare cluster of the window that
  passes the screen of chronoseg ([ref/sources.parquet](ref/sources.parquet)).
  A site scores the mean IoU of the prompts inside it. This is the primary
  score, and it is the deployment case. The blind windows hold 42 clusters,
  26 of them inside a reference outline.
- **Interior prompts.** One pixel inside each reference outline, the first
  in MD5 order ([points.sql](points.sql)). The blind windows hold 74.
- **Models.** Run E step 3,500 (the release), run B step 3,500, the earlier
  SAM 2.1 model `sam2.1-large-osm-e1` on its deployed path (two levels, score
  gate 0.17), and stock `facebook/sam3`. The three SAM 3 models read mask
  output 1 with zoom rule R0 over three levels and no score gate.
- **Score.** Site-mean IoU on a 10 m grid ([score.sql](score.sql)), the
  count of sites at 0.5 and 0.7, and for flare prompts the pairs of prompts
  that two masks join, inside one site and across two.
- **Once.** Each model draws once. The scoring query reproduced the recorded
  development and reserve scores of all four models before the run.
