---
license: other
license_name: sam-license
library_name: transformers
base_model: facebook/sam3
pipeline_tag: mask-generation
tags:
- geospatial
- remote-sensing
- segmentation
---

# SAM 3 industrial

SAM 3 industrial is a fine-tune of [SAM 3](https://huggingface.co/facebook/sam3)
that outlines an industrial facility on satellite imagery from one point. The
point is usually a gas flare or the source of a methane plume. The model
draws the fenced block around it: one refinery, one terminal or one chemical
plant, and not the whole industrial zone.

We trained it on 1,926 outlines from OpenStreetMap and Overture Maps that
Claude judges checked against Esri World Imagery, for use in Data Desk's
[Aerial](https://aerial.datadesk.eco/) map. One training run takes about 70
minutes on one rented GPU. A drawing takes about 12 seconds on an M2 MacBook
Air, most of it loading the model.

On 12 blind areas, the model scores a mean intersection over union (IoU) of
0.66 at flare prompts. Stock SAM 3 scores 0.28. The fine-tuned SAM 2.1 model
that we used before scores 0.66 too, so this release matches it and does not
beat it. [Benchmarks](benchmarks/) has the detail.

![Seventeen blind sites. The model's outline follows the reference at most of them.](benchmarks/blind.jpg)

***The 17 blind sites that hold a flare.*** *White marks the reference, cyan
this model, orange the earlier SAM 2.1 model and yellow the prompts. Each
title gives the IoU of this model and of SAM 2.1.*

## How to use it

The command needs [uv](https://docs.astral.sh/uv/) and Git LFS. It runs on
CUDA, on Apple silicon or on a CPU. The repository is the model directory, so
no access to the gated SAM 3 weights is necessary.

```sh
git lfs pull
engine/outline.py 51.8853 4.3027 > site.geojson
engine/outline.py sites.csv > sites.geojson
```

The first form takes a latitude and a longitude. The second takes a CSV with
the columns `lat` and `lon`, and copies its other columns to the output. The
command retrieves Esri World Imagery for each point. Set `TILES` to a
directory to keep the tiles.

Each feature has these properties. A point with no outline has a null
geometry.

| Property | Meaning |
|---|---|
| `outcome` | `candidate`, `clipped` (the outline touches the edge of the widest view) or `abstained` (score below 0.17, or under 0.1 ha) |
| `score` | The model's own estimate of its IoU |
| `level` | The view of the drawing: 0 is 2.5 km wide, 1 is 5 km and 2 is 10 km |
| `hectares` | The area of the outline |

From Python, the repository loads as a `transformers` model:

```python
from transformers import Sam3TrackerModel
model = Sam3TrackerModel.from_pretrained('.')
```

Read mask output 1. The model was trained on that output only, with one
positive point at the centre of the image.

Treat the polygons as proposals for review. A polygon does not establish who
owns the land.

## How it works

1. **Frame.** The runner takes a square of 1,024 pixels around the point, at
   about 2.4 m a pixel.
2. **Draw.** The model receives the image and one point at its centre. It
   returns a mask and a score.
3. **Zoom.** If the mask touches the edge of the image, the runner halves
   the resolution and draws again, twice at most.
4. **Shape.** The runner keeps the part of the mask under the point and
   simplifies its edge to within 10 m.

The model learned one convention: an outline is the ground inside one
continuous perimeter that one operator runs as one plant. A public road or a
canal between two fenced blocks divides two sites. [Training and
data](training/) gives the convention, the label rounds and the seven runs.

## Benchmarks

Each row is a mean over reference sites on the 12 blind areas. We fixed the
[protocol](benchmarks/#blind-protocol) before any model drew on them, and
each model drew once.

| Model | Flare prompts, 17 sites | Interior points, 74 sites |
|---|---:|---:|
| SAM 3 industrial (run E, step 3,500) | 0.656 | 0.545 |
| Run B, step 3,500 | 0.656 | 0.555 |
| SAM 2.1, fine-tuned earlier | 0.664 | 0.542 |
| Stock SAM 3 | 0.282 | 0.352 |

The difference between this model and SAM 2.1 is −0.008 at flare prompts,
with a 95% bootstrap interval from −0.09 to 0.09. On 12 reserve areas, which
we used to choose the checkpoint, the model scored 0.703 against 0.660. The
blind areas do not repeat that gain.

## Limitations

- The model does not beat the earlier SAM 2.1 model on areas it has not seen.
- Plants of 200 ha or more score 0.51 on the blind areas, and smaller plants
  0.74. The largest plants do not fit in the widest view.
- The model outlines any fenced or uniform surface: tidal flats, fields and
  housing beside plants. The score does not reject them.
- Adjacent plants are sometimes joined. On validation, 17 of 97 prompts with
  a neighbour covered more than half of it.
- Outdated or degraded imagery and inaccurate coordinates cause errors.

Imagery © Esri and its providers. Map data © [OpenStreetMap
contributors](https://www.openstreetmap.org/copyright) and [Overture Maps
Foundation](https://overturemaps.org/).

The code is under the [Apache License 2.0](LICENSE). The weights derive from
SAM 3 and are subject to the [SAM
License](https://huggingface.co/facebook/sam3/blob/main/LICENSE). The
[training labels](training/labels.parquet) derive from OpenStreetMap and are
under the [ODbL](https://opendatacommons.org/licenses/odbl/).
