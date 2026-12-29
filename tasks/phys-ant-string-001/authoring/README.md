# A route, a taut string and single-pin removals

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
The excerpt is in measurements.csv. Registration, endpoint coordinates, marked
positions and source file hashes are in registration.json. Source names in that
file are local aliases for Video 1, data 1 and data 2 respectively.

## Two checks of the answer

Run from the task root with Python, NumPy and OpenCV.

    python3 -B authoring/check.py

1. The source route is projected using the matrix, crop and scaling above. A
   local string-shortening check in straighten.py removes a corner if the
   triangle swept by pulling it tight contains no pin. Otherwise it follows
   the pin hull inside the swept region. Processing from either end agrees for
   the intact board and for every single removal of a contacted pin.
2. The reference solver uses input.mp4 alone with a manual transcription of
   the fixed letters in horizontal order and the two endpoint dots. It fits
   the circular badges and tracks the center of the moving green region
   relative to a background estimate. All 24 fitted centers round to the
   specified pixels. Across 640 samples, differences from the registered
   positions have median 12.90 px and maximum 22.59 px. The maximum is less
   than the distance from any reference segment to a pin. Linear interpolation
   between these two polylines, holding both endpoints fixed, crosses no pin.

## Why the answer is determined

Take vertical half-lines above and below each pin. Record the ordered
crossings by half-line and direction. Immediate reversals across the same
half-line cancel. A continuous motion avoiding pins preserves the reduced
sequence. The pixel solver verifies that for this route and all tested
removals the sequence runs monotonically left to right, once per pin line.
It does not assume this for an arbitrary trajectory.

A straight segment between chosen bends is feasible if it passes all
intervening pins on their required sides. Every competing curve must visit
the required half-lines in order. Connecting those visits by straight
segments cannot increase length. With positive horizontal gaps the total
length is strictly convex in successive differences of crossing heights.
The heights lie in a product of half-lines and the start is fixed, so the
minimizer is unique. At an unconstrained crossing both segments are collinear.
Thus the reference solver can minimize over straight links between pins and
endpoints. A bend on a point pin is the limiting contact for a vanishing radius.

The result is T B W D G V N A. Removing N makes V connect directly to END.
At the x-coordinate of A the resulting line is about 8.43 pixels above its
center, so A is also released. The reverse removal retains N. No other removal
frees another original bend.

## Controls and novelty

Subsampling the projected route every 15 frames succeeds for 15/15 starting
offsets, every 30 for 2/30 and every 60 for 0/60, retaining endpoints.
For the tracked route the corresponding counts are 15/15, 0/30 and 0/60.
These are tests of the two extracted routes, not model solve rates. Taking
just the last crossing of each pin line also suffices on this particular
route if followed by the geometry calculation. First crossings alone fail.

An uninformed guess of even the first letter has probability 1/24 under
the label permutation. The full ordered answer and release map are required.
A uniform ordered guess given eight distinct bends has probability
1/(24 × 23 × 22 × 21 × 20 × 19 × 18 × 17) before checking releases.
These bounds describe blind label guesses, not visual difficulty.

[PR 232](https://github.com/vision-last-exam/vision-last-exam/pull/232)
asks about the topology of real cords. This task asks for contact changes
after hypothetical removals from a board traced by a moving object. The
geometric stage is specific to this route, and a single solved pilot does
not establish the limits of trained people or other models.

## Packaged-input pilot

[Setup, input hashes, observed scores and limitations](pilot/README.md).
