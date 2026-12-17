# Benchmarks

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
