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

## In the Data Desk archive

From 17 December 2026 the archive draws its facility outlines with this
model, as `sam3-industrial-0.1.0`. `../data-desk/docs/archive/outlines.md`
describes the drawing runs.

- `../data-desk/etl/fetch/segments.d/` holds a copy of `engine/`. Copy the
  three files again after a change here, and change the version in `MODEL`
  (`engine/outline.py`).
- The server reads the weights from the raw run `data-desk/segments-model`.
  Publish a new run there with a new checkpoint.
- The private table `data-desk/outline-trials` holds this model's outlines
  at every Sentinel-2 flare cluster and fine-sensor methane plume of the
  archive, with the judge's answers. Review it at
  `https://aerial.datadesk.eco/?layer=data-desk/outline-trials`.
- `data/switch/` holds the run of 17 December: the 116,581 drawn points,
  the prompts, the scripts and the judge's reviews.

## Before a release

- The SAM License (`SAM-LICENSE`) lets a derivative be distributed under
  the same terms, with a copy of the license. Checked on 17 December 2026.
- Aerial links the model name on a facility card to
  `huggingface.co/data-desk/sam3-industrial`. That page does not exist
  yet.
- Make the GitHub repository public and add a Hugging Face remote, as
  `../pelican` has.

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
