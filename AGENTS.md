# SAM 3 industrial

`README.md` is the model card. This file is for work on the repository.

## Layout

- `model.safetensors`, `config.json`: run E step 3,500, in Git LFS. The
  repository root loads with `Sam3TrackerModel.from_pretrained`.
- `engine/`: `model.py` (load, predict, zoom rule), `esri.py` (tiles and
  chips), `outline.py` (mask to polygon, and the command).
- `training/`: trainer, validation, the released labels and the label
  pipeline. `training/README.md` records the dataset and the seven runs.
- `benchmarks/`: references, saved masks, scoring SQL and results.
  `benchmarks/README.md` records every figure.
- `data/`: not in Git. `data/INDEX.md` lists it. It holds the mosaics, the
  judge sheets, the run logs (`data/runs/`), all checkpoints that were kept
  (`data/weights/`), the window masks of the training session
  (`data/windows/`, scores in `data/windows.csv`), the tile cache of the
  benchmark (`data/tiles/`) and the archive run (`data/archive/`).

## History

The work was done in `../chronoseg` on 16 December 2026 and moved here on
17 December. `../chronoseg` keeps the Sentinel-2 method and made the flare
clusters and reference outlines of the benchmark areas. Its Git history has
the session notes (`PLAN.md`, `test/sam3.md`) as they stood.

## State on 17 December 2026

- The blind areas are spent. Run E step 3,500 scores 0.656 there, run B
  0.656 and the earlier SAM 2.1 0.664. A new claim needs new areas.
- Louis's visual review finds run E better than SAM 2.1. That review is not
  recorded in the repository. IoU against catalogue outlines does not
  measure the one-block convention.
- The reserve areas chose the checkpoint, so they are not a test.
- No rented machine is running. Vast instance 66389061 was destroyed after
  the benchmark.
- `origin` is the private repository `data-desk-eco/sam3-industrial`.
  There is no Hugging Face remote.

## Before a release

- Read the SAM License and confirm that the weights can be redistributed
  under it. The README states that they are subject to it.
- Make the GitHub repository public and add a Hugging Face remote, as
  `../pelican` has.
- `benchmarks/s2.parquet` is unreviewed. It is in the archive only as the
  private table `data-desk/outline_trials`, which no other table reads.
  `../data-desk/docs/archive/canonical.md` describes the table. To deliver
  a new run, name the GeoJSON for the model and hand over every file:
  `fetch/research trials sam3-industrial.geojson`, then
  `make publish/data_desk/private/outline_trials`, in `../data-desk/etl`
  under `data-desk env`.
- Review the run at
  `https://aerial.datadesk.eco/?layer=data-desk/outline-trials`. The page
  hides the facility outlines.
- The archive names this model `sam3-industrial`. The table gates, smooths
  and de-duplicates the outlines: 615 of 1,743 are candidates.
- `../data-desk` has one local commit that is not pushed: the judge's rule
  as the block convention (`etl/judge/rule.md`, `tasks/check.md`,
  `tasks/examine.md`). It changes how the server judges every facility.
  Louis decides when it goes live.
- The pipeline treats a model named `sam…` as the old SAM 2.1
  (`outline_prompts.sql`, `targets.sql`, `outline_candidates.sql`, and
  Aerial's `card/facility.js`). Change that before `fetch/segments` draws
  with this model.
- The next step into the facilities system is a model option in
  `../data-desk/etl/fetch/segments`, so that its drawings reach the judge.

## Open items

- Large plants: 0.51 on blind sites of 200 ha or more, and the widest view
  is 10 km.
- False positives on tidal flats, fields and housing. Run F's negatives
  gate them at a cost in IoU (`data/weights/sam3-f3500.pt`).
- Steps 4,000 to 5,000 of runs E and F were never scored on the areas.
- A second proposal round, the bulk Overture round and the
  `nosite-recheck.csv` rejects, as `training/README.md` describes.

## Conventions

- Minimal code, no comments, 80 columns, few dependencies. DuckDB SQL for
  data, Python through `uv run` scripts.
- One-line commit messages on `main`.
- Every figure in a README comes from a file or a query in the repository.
- Never score a model on new blind areas more than once.
