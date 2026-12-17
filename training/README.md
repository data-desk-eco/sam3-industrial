# Training

We fine-tuned `facebook/sam3` (`Sam3TrackerModel`) on 1,926 outlines of
industrial sites on Esri World Imagery. The model takes one point prompt and
draws the fenced block around it. The released weights are run E at step
3,500. Seven runs are recorded here: 1, A, B, C, D, E and F.

[labels.parquet](labels.parquet) holds the outlines, [points.parquet](points.parquet)
the real prompt points and [negatives.parquet](negatives.parquet) the centres
of the negative chips of run F. [labels.sql](labels.sql) builds all three from
`data/`.

## Label convention

An outline is one operating site: the ground inside one continuous perimeter
that one operator runs as one plant. The outline follows the outside edge of
the perimeter: fence, bank, shoreline or edge of prepared ground. It includes
open ground, ponds and green buffer that the perimeter encloses.

- A dividing line is internal when it ends inside the perimeter or branches
  into yards, and pipe bridges, working surface or service lanes continue
  across it. The blocks on both sides are one site.
- A dividing line is a boundary when it is a through-road, canal or corridor
  that continues past the plant at both ends, with separate fences or gates on
  each side. The blocks are separate sites.
- A complex divided by a canal or public road is one outline for each fenced
  block. One pipe or conveyor across the gap does not join them.
- A tank farm or jetty across a road is part of the plant only inside the same
  fence line, or with more than one crossing and a shared gate.
- A flare, pit or vent outside the fence is not in the outline. The outline
  stops at the fence.
- An outline is rejected when its perimeter cannot be followed on the imagery,
  when it is one train or one part of a fenced plant, or when it is a lease,
  licence or parcel with no visible perimeter.

Large complexes such as Freeport and Ras Laffan are therefore several sites.
From the Dev round on, any fenced industrial block counts, not only oil and
gas plants.

## Dataset

The dataset is version 5 (`data/v5-trained/`). `tier` in `labels.parquet` names
the round of each site.

| Round | Tier | Source | Candidates | Trained |
|---|---|---|---:|---:|
| Earlier | `inspected`, `judged` | Outlines accepted before, for Pelican and by the archive judge | 742 | 405 |
| New | `new` | OSM refineries, processing plants and LNG terminals of 3 to 3,000 ha | 1,200 | 439 |
| New2 | `new2` | OSM outlines with a Sentinel-2 or plume prompt | 487 | 188 |
| New3 | `new3` | OSM outlines in dense clusters or within 500 m of an accepted site | 700 | 228 |
| Split | `split` | Rejected multi-block outlines cut along OSM roads, fences and sub-plots | 566 | 61 |
| Dev | `dev` | Outlines in or near the 29 development windows | 279 | 123 |
| Dev2 | `dev2` | Outlines near 13 further released windows | 219 | 81 |
| Ovt | `ovt` | Overture road cells | 624 | 159 |
| Prop | `prop` | Proposals of run B step 3,000 inside multi-block outlines | 1,115 | 242 |

The split is 1,843 training sites and 83 validation sites. The median site is
22.5 ha. 1,369 sites are under 50 ha, 430 are 50 to 200 ha and 127 are 200 ha
or more. Two are over 1,000 ha. 479 training sites have another accepted block
within 500 m.

### Judging

Claude judges examined every candidate on a sheet of Esri imagery with the
outline, its neighbours and the numbered prompt points. An outline that was
accepted before got one audit pass. Every new outline needed an accept from
two independent passes. A site that lacks a pass is left out.

Six judge batches ended part-way. The session notes record the API safeguard
as the cause for all but Q2-04. The batches were not run again, so their
unjudged sites are out: C-02 (62 of 122 sites unjudged), E-04
(47 of 113), G-01 (81 of 111), G-02 (all 111), H-02 (33 of 111) and Q2-04
(29 of 83).

### Rulings

- A split piece is dropped when the convex hull of its parent is more than 10
  times the area of the parent. These are scattered oil-field relations.
- A split piece under 8 ha is dropped when a sibling lies within 40 m.
- A proposal that covers more than 80% of its parent was not judged. A
  proposal with a straight edge from a truncated chip is dropped.
- A proposal is dropped when it is under 5 ha, or under 8 ha with an accepted
  neighbour within 500 m.
- An addition that overlaps an earlier outline by more than 20% of the smaller
  one is dropped.
- A split divider counts when it crosses the outline from boundary to
  boundary. Pieces are at least 3 ha.

### Prompts

285 sites have real prompt points: 928 points, of which 873 are at 266
training sites. The other samples use a random point inside the outline.

| Source | Points | Outside the outline |
|---|---:|---:|
| Tanager | 371 | 38 |
| Global Airborne Observatory | 208 | 9 |
| Sentinel-2 flare clusters | 117 | 31 |
| AVIRIS-NG | 90 | 4 |
| AVIRIS-3 | 89 | 1 |
| EnMAP | 24 | 0 |
| PRISMA | 15 | 0 |
| Landsat 8 | 14 | 0 |

The points are Sentinel-2 flare clusters and the sources of methane plumes.
EnMAP, PRISMA and Landsat 8 sources count only inside the outline. VIIRS
positions and OSM flare stacks are not used. A point outside the outline, or
one shared between blocks, is kept only when every judge that saw the site
listed it. The positions in `points.parquet` are pixel centres of the closest
zoom level, within 2.1 m of the source positions.

### Validation split and exclusions

Validation is Iran outside the Asaluyeh area (30 km), plus Rotterdam,
Dongying, Mesaieed and Ufa. Sites within 10 km of each other form a group, and
a group is never divided. The 83 validation sites are 46 in Iran, 18 in the
Netherlands, 11 in China, 5 in Qatar and 3 in Russia. 12 are 200 ha or more
and 19 have real points.

Each site has mosaics at three zoom levels: about 2.2, 4.4 and 8.8 m a pixel.
No training mosaic overlaps a validation mosaic, and no mosaic touches a
reserve window, a blind window or a bulk plant. Candidates were also excluded
within 5 km of those windows and within 0.05° of the bulk plants, which are 69
plants of an earlier test. The nearest outline is 5.2 km from a reserve or
blind window of the [benchmarks](../benchmarks/) and 4.7 km from a bulk plant.
The dataset does include outlines in and around the
development windows, so for runs E and F those windows are not a test.

### Negatives

Run F also trained on chips with no plant under the prompt. Candidates are 3
to 15 km from a training or validation site and at least 1,500 m from any
known industrial outline, facility, flare or detection. Chips with a blank,
cloudy or pixelated image were dropped, and so were chips with an Overture
building of 8,000 m² or more within 800 m of the centre. Of 1,510 clean chips,
run F used the 622 that had passed the building filter when it started: 480
for training and 142 for validation. 119 of the 142 are in Iran. The `class`
column is a noisy label by colour and texture.

## Recipe

Every run starts from the original `facebook/sam3` weights in float32.

- **Trainable parts.** Vision encoder blocks 13 to 31, the neck, the prompt
  encoder and the mask decoder. Blocks 0 to 12 are frozen.
- **Samples.** A 1,024 px crop centred on a prompt at one zoom level, resized
  to 1,008 px. `REAL` is the share of samples at sites with a real point. The
  others take a random interior point. A sample uses the first level at which
  the whole block fits in the crop, or a closer one. With probability `WIDE`
  it uses a wider level. Sites with a neighbour count double, and each size
  class (under 50 ha, 50 to 200 ha, 200 ha or more) has a minimum share.
- **Loss.** 5 × binary cross-entropy plus dice on mask output 1 at 288 px,
  plus the squared error of the predicted IoU. `NEG` adds weight to the
  cross-entropy on pixels of other accepted blocks in the crop.
- **Optimiser.** AdamW with weight decay 0.01, a one-cycle schedule with 6%
  warm-up, gradient clipping at 1 and batch size 6. The peak learning rate is
  0.0001 for the decoder and prompt encoder and 0.00001 for the encoder. The
  encoder runs in BF16 autocast.
- **Augmentation.** Flips, 90° rotations, and brightness, contrast and
  saturation within ±10%.
- **Readout.** Mask output 1 and its score. Prediction starts at the closest
  level. If the mask touches the edge of the chip, it moves one level wider,
  up to the third level (about 10 km across).

| Variable | Default | Effect |
|---|---|---|
| `DATA` | `data` | Directory with `sites.csv`, `chips.csv`, `points.csv` and the mosaics in `m/` |
| `SAMPLES` | 36000 | Samples, drawn once from `SEED`. Steps are `SAMPLES / BATCH`. |
| `BATCH` | 6 | Batch size |
| `CKPT` | 1000 | Steps between checkpoints |
| `SEED` | 0 | Seed of the sample list |
| `REAL` | 0.5 | Share of samples at sites with a real point |
| `WIDE` | 0 | Share of samples at a level wider than the first fit |
| `BIG` | 0.1 | Minimum share of each size class among real-point samples |
| `NEG` | 0 | Extra cross-entropy weight on other blocks in the crop |
| `HEAD`, `BODY` | 1e-4, 1e-5 | Peak learning rates of the decoder and the encoder |
| `NEGS` | unset | A second dataset directory with negative chips |
| `NONE` | 0 | Share of samples from negative chips, with empty targets |
| `GPU`, `VGPU` | 0, 1 | GPU for training and for validation |
| `TOKEN` | 1 | Mask output that is trained and read out. Empty means the top score. |
| `RULE` | 0 | Zoom rule of the readout. 0 is the rule described above. |
| `MODEL` | `facebook/sam3` | Base model |

The machine was a rented Vast.ai instance with two RTX PRO 6000 Blackwell
Max-Q GPUs of 96 GB each, at $2.83 an hour. A run uses one GPU and 33 GB of
its memory. Run E took 69 minutes for 5,000 steps, which is about $1.60 at
half the machine's rate. The five-thousand-step runs took 64 to 80 minutes.

## Runs

| Run | Data | Settings | What happened |
|---|---|---|---|
| 1 | Version 1: 987 sites, wider levels only where the block needs them | `REAL=0.3 SAMPLES=36000` | Joined more neighbouring plants with more steps, mostly at the widest level |
| A | As run 1 | `NEG=4 REAL=0.3 SAMPLES=30000 CKPT=500` | Fewer joins early. The drift with more steps remained. |
| B | Version 2: all three levels for every site | As A, with `WIDE=0.35 BIG=0.05` | Cut the joins. Step 3,000 is the only checkpoint of runs 1, A and B within the join limit. |
| C | Version 3: 1,260 sites, more adjacent blocks, corrected neighbour masks | As B | Steadier checkpoints, no higher peak |
| D | As run C | As B, with `HEAD=3e-5 BODY=3e-6` | Did not steady the join rate |
| E | Version 5: 1,926 sites | As B | Released at step 3,500 |
| F | Version 5 and 480 negative chips | As B, with `NONE=0.1` | Rejects negatives. Lower IoU than run E. |

`training/vals` validated each checkpoint as it appeared. Each validation
site gets one interior point and its real points. The score is the mean over
sites of the IoU between the final mask and the outline. A join is a prompt
whose mask covers more than half of a neighbouring outline. The join rate is
the share among prompts with a neighbour in the chip. The limit that we fixed
before training is 5%.

Each cell is the IoU and the join rate.

| Step | 1 | A | B | C | D | E | F |
|---:|---|---|---|---|---|---|---|
| 500 | | .772, 7.4% | .778, 22.4% | .723, 18.3% | .729, 14.5% | .693, 32.0% | .661, 26.8% |
| 1,000 | .813, 10.3% | .806, 7.2% | .816, 22.2% | .783, 10.8% | .755, 16.1% | .745, 17.5% | .760, 13.4% |
| 1,500 | | .802, 21.4% | .818, 21.0% | .773, 3.2% | .755, 5.8% | .772, 12.4% | .746, 29.9% |
| 2,000 | .820, 21.2% | .818, 19.4% | .814, 13.0% | .773, 18.2% | .772, 18.2% | .784, 16.5% | .758, 6.2% |
| 2,500 | | .834, 12.4% | .816, 6.1% | .782, 20.1% | .762, 23.1% | .774, 23.7% | .808, 14.4% |
| 3,000 | .823, 23.7% | .832, 16.5% | .820, 3.1% | .817, 10.1% | .792, 10.1% | .822, 13.4% | .806, 10.3% |
| 3,500 | | .822, 20.4% | .819, 10.2% | .790, 17.7% | .790, 14.6% | .811, 17.5% | .802, 17.5% |
| 4,000 | .824, 18.4% | .826, 12.4% | .826, 15.3% | .790, 21.2% | .804, 15.6% | .800, 18.6% | .793, 21.6% |
| 4,500 | | .833, 15.5% | .821, 13.3% | .794, 17.5% | .799, 15.2% | .795, 17.5% | .792, 21.6% |
| 5,000 | .823, 17.3% | .832, 15.5% | .817, 13.3% | .793, 17.6% | .799, 14.6% | .800, 17.5% | .794, 21.6% |
| 6,000 | .822, 17.3% | | | | | | |

The columns use three validation sets, so compare only within a set. Runs 1,
A and B have 120 sites and 191 prompts. Runs C and D have 166 sites and 245
prompts. Runs E and F have 83 sites and 138 prompts. Run A validated on files
where small sites have no wider level, so its join rates are not comparable
with those of run B. On the set of runs 1, A and B, the original SAM 3 weights
score .484.

No checkpoint of run E or F is within the join limit on validation. We chose
run E step 3,500 on the reserve windows of the [benchmarks](../benchmarks/).
Its validation figures, with run F at the same step:

| | Run E step 3,500 | Run F step 3,500 |
|---|---:|---:|
| IoU, 83 sites | .811 | .802 |
| IoU at real points, 19 sites | .923 | .831 |
| IoU under 50 ha, 51 sites | .779 | .782 |
| IoU at 50 to 200 ha, 20 sites | .850 | .844 |
| IoU at 200 ha or more, 12 sites | .884 | .814 |
| Joins, of 97 prompts with a neighbour | 17 | 17 |
| Negatives with a score under 0.17, of 142 | 35.9% | 98.6% |
| Plant prompts with a score under 0.17, of 138 | 0% | 0% |

Six of run E's 17 joins are the 8 prompts of one site that ends at the widest
level. Seven are in the Netherlands.

## What did not help

- Neighbour weighting alone (run A) and a third of the learning rate (run D).
- Reading out the mask with the highest predicted IoU. On the validation set
  of runs 1, A and B the original weights score .173 that way, against .484
  for mask output 1. Outputs 0 and 2 score .017 and .137.
- Three other zoom rules (`RULE=1`, `2` and `3` in
  [`engine/model.py`](../engine/model.py)). Most masks that are too small are
  too small at the first level, where no rule looks further.
- Road splits and Overture road cells as sources of labels. 61 of 566 split
  pieces and 159 of 624 road cells reached training.
- Negative chips (run F) work as a gate but cost accuracy. The IoU at real
  points falls from .923 to .831, and at 200 ha or more from .884 to .814.

## Known weaknesses

- The join rate on validation is above the 5% limit at every step of runs E
  and F.
- Few sites have real points (285 of 1,926), and few are large (127 of 200 ha
  or more).
- Some accepts in chemical parks have low confidence.
- The largest plants still touch the edge of the widest chip, so their masks
  end in a straight line.
- Split and proposal pieces are parts of large plants. They may push the model
  towards sub-units of large plants. We did not confirm this.
- The model outlines any fenced, rectilinear or uniform surface: tidal flats,
  marsh, dredged islands, fields and housing beside plants. The negatives of
  run F are all 1,500 m or more from industry, so they do not test these.
- Where Esri imagery is degraded, for example on the Kuwait coast, the model
  draws blobs.
- `data/v5-trained/chips.csv` and `points.csv` repeat the rows of the 242
  proposal sites. The sampler keeps the repeats, so at the 26 proposal sites
  with real points a closer level is drawn a little more often.
- One outline in `labels.parquet` is not a valid polygon
  (`OSM_w373362980_p1`). It trained as it is.

## Reproduce

The outlines derive from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
(ODbL) and [Overture Maps](https://overturemaps.org/). The imagery is © Esri
and is not redistributed. Training needs the mosaics of `data/m/`, which
[`labels/cut.py`](labels/cut.py) cut from Esri World Imagery tiles. The
scripts in [`labels/`](labels/) record how the dataset was built.

Run from the repository root, in a Python environment with torch,
transformers, numpy, pillow, scipy and duckdb. Download `facebook/sam3` first,
because `training/go` sets `HF_HUB_OFFLINE=1`.

```sh
duckdb < training/labels.sql

R=data/run && mkdir -p $R/m && cp data/v5-trained/*.csv $R
for d in m up-v5/m-others; do
  find "$PWD/data/$d" -type f -exec ln -sf {} $R/m/ \;
done
DATA=$R WIDE=0.35 BIG=0.05 NEG=4 REAL=0.3 SAMPLES=30000 CKPT=500 \
  GPU=0 VGPU=1 sh training/go
```

`training/go` writes the sample list (`samples.csv`) and its mix (`mix.csv`).
Then it starts [`train.py`](train.py) and [`vals`](vals) in the background.
The log is `sam3.log`, and the checkpoints are `sam3-STEP.pt`. `vals` runs
[`val.py`](val.py) and [`val.sql`](val.sql) on each checkpoint. They write
`val-sam3.csv`, `val-sam3-summary.csv`, `val-sam3-choice.csv` and
`val-sam3-gates.csv`. The files of each recorded run are in `data/runs/`.

The sample list depends only on the dataset, the seed and the settings. With
these settings it repeats the list of run E. For run F, add the negatives:

```sh
N=data/negs && mkdir -p $N && cp data/v5-trained/neg/*.csv $N
ln -s "$PWD/data/neg/m" $N/m
export NEGS=$N NONE=0.1
```

[`check.py`](check.py) checks a dataset directory for missing mosaics, empty
masks and points too close to a mosaic edge. Do not run it with `NEGS` set.
