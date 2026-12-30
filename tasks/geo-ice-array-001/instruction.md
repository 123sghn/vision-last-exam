# Where did the ice pull apart?

Thirty-three drifting stations ride a moving field of sea ice. The average motion was recorded, but later station positions and the order and orientation of three satellite images were lost. Recover the maps and estimate how each station moved **relative to the array as a whole**.

## The survey

All five grayscale satellite mosaics in `/workspace/` cover exactly the same 1024 × 1024 polar grid, with a nominal spacing of 256 projected metres per pixel. No map was rescaled. Pixel-center coordinates start at (0,0) at the upper left, with x right and y down.

- `pilot.png` and `base.png` are upright, five days apart, with the pilot earlier. Their corresponding noon station arrays are `pilot_xy` and `base_xy` in `/workspace/station.json`. The hardware is too small to see. Use ice patterns around the surveyed sites.
- The later surveys A, B and C are two, four and twelve days after the base. `K.png`, `M.png` and `W.png` are these three maps in unknown order, each turned by a different multiple of 90 degrees. Each map belongs to exactly one survey.
- The three entries of `mean_steps_from_base` give the mean displacement of the 33 stations from base to each survey in A, B, C order, **not** the step from the preceding date. All coordinate data are in upright base pixels. A daily mosaic and a noon position need not be simultaneous. Cloud texture may move independently of the ice. The ice can rotate and open along narrow leads.

## Return

Write a UTF-8 JSON object at `/workspace/answer.json` with exactly the keys `A`, `B` and `C`. Each value is a list of exactly 34 pairs.

1. First give `[map, turns]` as two integers. Use 0 for K, 1 for M or 2 for W. Give the number of clockwise quarter turns (0 through 3) needed to restore the supplied map to upright.
2. Then give 33 `[dx,dy]` pairs in the same order as `base_xy`. Each is the station's displacement from its base position **minus the mean displacement** for that survey. Express both components in upright pixels. Use finite numbers. The list need not sum to exactly zero.

All three maps and all three rotations must be correct. For the 99 vectors, the square root of the mean **squared Euclidean error** across all 99 must be at most 3 pixels. The reference uses independent noon positions projected into the image grid. The limit is inclusive and applies to the entire field. No individual vector has a separate cutoff. Score 1 only if every condition holds, else 0. Invalid JSON, duplicate or unexpected keys, wrong lengths, wrong types, missing fields and files larger than 1,048,576 bytes score 0.
