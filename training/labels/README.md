# Label pipeline

These scripts built the dataset of [labels.parquet](../labels.parquet). They
are a record, not a one-command rebuild. Each ran once, in the order below,
against the state of `data/` at that time. They read the Data Desk archive,
Overture Maps, the ohsome API and Esri World Imagery tiles. Between the steps,
Claude judges examined sheets and wrote verdicts to `data/judge/out/`. Some
inputs grew after a step ran, so a step that runs again can give more rows
than the file it first wrote.

The paths are those of this repository, and every script runs from its root.
`pool.sql` also reads the labels of the sibling repository `../pelican`.
[`ref/`](ref/) holds the three inputs that are not in `data/`: the windows
(`areas.csv`), the lists of development (`nearby`, `patches`, `other`),
reserve and blind windows, and the bulk plants (`bulk.csv`).

1. `pool.sql`, `new2.sql`: the candidate pool and prompts of the first rounds
   into `fac.csv`.
2. `sheet.py`, `batch.sh`: judge sheets and batches for any candidate file.
3. `flares.sql`, `prompts.sql`, `review.sql`, `final.sql`: allowed prompt
   points, review sheets and the kept points.
4. `cut.py`: Esri tiles, and the mosaic, mask and neighbour mask of each
   level.
5. `grey.py`, `sites.sql`, `points.py`, `counts.sql`: blank-tile scan, split,
   points per level and counts (version 1).
6. `levels.sql`: every level for every site (version 2).
7. `new3.sql`, `near3.sql`, `flares3.sql`, `v3.sql`, `others.py`: the
   dense-cluster round and version 3.
8. `multi.sql`, `osm.py`, `overture.py`, `ohsome.py`, `ohmerge.py`,
   `split.py`, `cap.sql`, `flares-split.sql`: the split round.
9. `dev.sql`, `dev2.sql`: candidates near the released windows.
10. `propose.py`, `prop.sh`, `propfilter.py`: model proposals, their sheets,
    batches and levels.
11. `verdicts.sql`: the merge of the first verdicts.
12. `v5`, `v5.sql`: the merge of every judged source into version 5. `stage`:
    the outlines (`geom-v5.csv`), the file list and the CSVs for the training
    machine.
13. `qa.py`, `qa9.py`, `qa11.py`, `qapieces.py`: contact sheets.

The variants of `near3.sql` and `flares-split.sql` for the Dev and Dev2 rounds
and the second split round ran as `sed` substitutions of the input and output
names. They are not separate files.

The Overture round, in the order of its inputs and outputs:

1. `ovt-arc.sql`, `ovt-cx.sql`: archive facilities and the complexes to
   search.
2. `ovt-cells.py`, `ovt-m1.sql`: cells between Overture roads and water, and
   the first candidates.
3. `ovt-lu.sql`, `ovt-lu2.sql`, `ovt-m2.py`, `ovt-geo.py`, `ovt-m2.sql`:
   Overture land-use polygons and the second candidates. None of these was
   judged.
4. `ovt-cand.sql`, `ovt-cut.py`, `ovt-batch.sh`: the candidate file, levels
   and judge batches.
5. `ovt-fac.sql`, `ovt-sites.sql`: the inputs to `v5`.

The negatives: `neg.sql` draws candidates, `neg.py` cuts and classifies the
chips, `negb.py` drops chips near large buildings and `negqa.py` makes the
contact sheet. `neg.sql` reads `data/sites-v4.csv`, an intermediate file that
was not kept.

Of these steps, `v5` still reproduces its outputs from `data/`: it writes
`sites-v5.csv`, `chips-v5.csv` and `points-ok-v5.csv` byte for byte. The
trainer and the dataset checks are in [`training/`](../).
