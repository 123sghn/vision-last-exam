# Contact reversals along a moving tether

## What is measured

[Gelblum et al., eLife 9:e55195](https://doi.org/10.7554/eLife.55195), Video 1,
[Source data 1](https://cdn.elifesciences.org/articles/55195/elife-55195-data1-v3.zip)
and [Source data 2](https://cdn.elifesciences.org/articles/55195/elife-55195-data2-v3.zip),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [NOTICE](../NOTICE).

The ants and transported ring are real. Pins and string are a geometric
question about the displayed motion. There was no measured physical string.
Only the visible centers of the 24 letter badges serve as obstacles. The
board ignores unmarked objects, real-world depths and the radius of each badge.

The clip keeps the first 640 frames of the already accelerated publication video.
It crops x in [0,980) and y in [90,610), enlarges both dimensions by 1.5,
adds fixed landmarks and removes sound. The study trajectory and block
locations informed selection of this region, duration and pin set. The letters
were assigned with NumPy default_rng(72941), permuting A through X. No
positions or motion tracks are included in the solver workspace.

## Evidence and limits

The published description mentions 260 blocks. The fitted data record
1360017_275 contains 220 blocks. The record match is inferred from registration.
The count discrepancy remains unresolved. We use the study track as a check
against independent tracking of the actual video. No unmarked block is scored.

The means of the four corners from the cubes file give block centers. At
source frame 210 in the left 1188 columns, grayscale connected components
under 119 with areas between 80 and 460 pixels provide registration targets.
Nearest neighbors and a projective RANSAC fit put 179 different projected
centers within 7 pixels of distinct dark blobs, with median residual 0.685 px.
The load trajectory aligns starting at zero-based row 3078, stepping 200/30
rows per displayed frame and rounding to the nearest row. These choices
come from alignment to visible geometry and motion, not independent time codes.

## Why the final path is insufficient

A reel takes up slack continuously. At each new position, the triangle swept out by the last segment may release a turn or expose a chain of contacts. Shortening just once at the end loses the intermediate states. The revised objective uses the original movie and replaces the pin-removal question with one ordered list.

Run `python3 authoring/replay.py` in the task directory with NumPy and OpenCV. A second implementation straightens each prefix from the moving end and compares it to the incremental calculation. Both methods agree on all 640 prefixes of each track. The registered study track and the independent green-pixel track yield the same final path, **TBWDGVNA**, and the same answer, **G then A**. The minimum distance between any pin and any segment of the ring trajectory is 38.18 pixels on the registered track and 28.90 pixels on the video estimate. These are clearances of the moving endpoint, not margins for the instantaneous contact angles.

On the registered track, G holds over frames 425–432, releases over 433–444 and engages again from 445. A holds over 589–606, releases over 607–619 and engages again from 620. Frame numbers start at zero. Other pins remain engaged throughout each gap. Exact transition frames vary slightly with the track and are never scored. The five-frame persistence threshold suppresses grazing fluctuations. It was chosen after inspecting the recording. Both tracks yield the same answer at every threshold from two through seven frames.

## Sampling control

Retain the endpoints, sample every k frames at each of the k possible offsets and linearly interpolate the other positions. Each cell counts offsets recovering the full-resolution result.

| Step | Final path, registered | Final path, video | New answer, registered | New answer, video |
|---:|---:|---:|---:|---:|
| 5 | 5/5 | 5/5 | 5/5 | 5/5 |
| 10 | 10/10 | 10/10 | 6/10 | 8/10 |
| 15 | 15/15 | 15/15 | 1/15 | 2/15 |
| 20 | 20/20 | 20/20 | 0/20 | 0/20 |
| 30 | 2/30 | 1/30 | 0/30 | 0/30 |

A final-shape shortcut gives identical results at all 20 offsets in the fourth row, even as both transient events become difficult to recover. Denser subsampling can succeed. This is one approximation on a fixed clip. Both [blind trials](pilot/README.md) solved the revised task.

A uniform guess of two distinct ordered pins among 24 has probability 1/552. Even given the final path and answer length, uniformly choosing two positions out of eight gives 1/28. The study coordinates are a registered cross-check on the same recording. The pin-and-string construction is hypothetical and makes no claim about force in the experiment.
