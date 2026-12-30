# Street survey evidence

## What has to be seen

A street survey has permits for just three cars. The same three must be removed everywhere. An individual section can appear tight because a car is across the street at a sharp angle, far from the next obstacle. Recovering an effective plan requires following those vehicles through the turn and measuring the depth of the relevant corners.

In G, compare P14, the broadside dark SUV at frame 38, with P28, the pale blue hatchback at frame 32. Both affect the view at frame 30. Moving P12, P14 and P21 gives 7.819 m in G and a street-wide minimum of 4.699 m. Substituting P28 for P14 leaves only 4.016 m in G and makes the plan unacceptable. In contrast, substituting P19 for P21 sacrifices some width in F to gain width in K and is acceptable at 4.202 m overall. The grader accepts either triple with a width estimate within 0.55 m of the bottleneck for that triple.

The question couples vehicle identity, 3D size and orientation, moving camera registration and collective clearance. Only one shared decision and its minimum width are requested. Existing work on relative camera motion ([#154](https://github.com/vision-last-exam/vision-last-exam/pull/154)) and trajectory matching ([#366](https://github.com/vision-last-exam/vision-last-exam/pull/366)) does not require an envelope supported by multiple surveyed vehicles. The multi-solution placement idea is related to [#105](https://github.com/vision-last-exam/vision-last-exam/pull/105), which tests endpoints on parts within a view. Here depth, changing poses and the joint optimum across opposite rows all affect feasibility.

## Independent measurements

[The KITTI Vision Benchmark Suite](https://www.cvlibs.net/datasets/kitti/) distributes [tracking data and documentation](https://www.cvlibs.net/datasets/kitti/eval_tracking.php) under CC BY-NC-SA 3.0. See NOTICE. The official tracking devkit describes human annotation of vehicle boxes in 3D Velodyne point clouds. We use these documented survey rectangles as the target, including their finite precision. Image tracking and the stereo reference do not generate any target corners.

All assets come from **training sequence 0009**. The original archives at the KITTI [S3 host](https://s3.eu-central-1.amazonaws.com/avg-kitti/) have the following names.

| Archive | Selection |
|---|---|
| [Color camera 2](https://s3.eu-central-1.amazonaws.com/avg-kitti/data_tracking_image_2.zip) and [color camera 3](https://s3.eu-central-1.amazonaws.com/avg-kitti/data_tracking_image_3.zip) | training/image_02/0009 and training/image_03/0009, even source frames 62 through 250 inclusive |
| [Tracking labels](https://s3.eu-central-1.amazonaws.com/avg-kitti/data_tracking_label_2.zip) | training/label_02/0009.txt |
| [Calibration](https://s3.eu-central-1.amazonaws.com/avg-kitti/data_tracking_calib.zip) | training/calib/0009.txt, P2 and P3 |
| [Tracking devkit](https://s3.eu-central-1.amazonaws.com/avg-kitti/devkit_tracking.zip) | devkit/readme.txt, pose and dimension conventions |

The 95 synchronized pairs retain a continuous traverse at a nominal 5 fps. Rendering removes one top row, softens the lower region containing registration plates, obscures a billboard and a pedestrian, stacks the views and encodes H.264 without audio or source tags. The crop explains the one-pixel vertical correction. Frames 95 to 99 repeat a contact sheet of marked crops from the privacy-filtered upper views. The frozen sighting positions in sightings.json were selected to identify the vehicles. Each lies inside the corresponding official box with no closer labeled vehicle rectangle at the marked pixel. The crops can be located by matching their upper portions against the submitted video. All 35 frame numbers and center positions are recovered exactly. The lowest normalized correlation is 0.9985 and the smallest lead over another frame is 0.0901.

We chose the drive for dense rows, a sharp change of viewing direction and several occluded vehicles. Sections cover the straight approach, corner, second street and the narrowing around the bend. Their lists include only cars with official labels at the reference frame and an identifying view in the drive. These are deliberately overlapping survey jobs. A listed car can affect several placements. The group lists, frames and 35-car set were fixed before scoring the stereo reference. We did not filter jobs by model outcome or cut low-performing jobs. The earlier version supplied close-view coordinates and requested passages without moving any cars. Both earlier trials solved that version. This version uses the same section lists and the 0.55 m width tolerance, replaces the coordinate cues and adds a single shared decision. We inspected the labels and compared possible relocation rules on this drive during development. The authoring process had access to the official labels and reviewed errors, including whether the intended car or a foreground occluder was being measured. This is an aided reproducibility demonstration. Model evaluation requires a separate blind trial.

## Reconstructing the target

In this directory, id_map.json translates shuffled IDs to official track IDs. The 65 unmodified rows in boxes.txt, apart from whitespace, are sufficient for offline reconstruction. For each section, source frame = 62 + 2 times the supplied frame. From each row take the length l, width w, center x,z and vertical-axis rotation t. Rotate each pair u = ±l/2 and v = ±w/2 into the XZ plane as (x + u cos t + v sin t, z − u sin t + v cos t). Round each resulting coordinate once to integer millimetres.

For fixed slope b the inner supports have intercepts max over left corners of (X − b Z) and min over right corners of (X − b Z). Their difference is the largest possible horizontal width. This piecewise-linear function reaches its maximum at a slope boundary or an intersection between two supports of the same group. Rebuild enumerates all of those candidates using rational arithmetic. It repeats the calculation for every local subset of up to three deletions that leaves both groups populated. Of 6,545 possible triples, 6,308 are eligible. Only two have minimum width within 0.55 m of the best. Thus even a uniform guess restricted to eligible triples has probability at most 2/6308, or 0.032%, before estimating the width. The judge looks up the widths derived from those 260 corners.

Run from the task directory, without any network access.

```sh
python3 authoring/rebuild.py
python3 authoring/contact.py
python3 authoring/roster.py
```

The first two commands also accept the original training/label_02/0009.txt as a final argument to verify the excerpts against the official file. With both image trees unpacked beneath a common directory, run `python3 authoring/render.py <directory> <new-file.mp4>` using OpenCV and FFmpeg. It refuses to overwrite the output. The exact encoded hash may differ with different encoder builds.

| SHA-256 input | Digest |
|---|---|
| Official tracking label file | 3bfe22ce430bdfb73923c4df2778879b3b637dfa00e8d5e4a2c42f0cfb97c953 |
| Calibration file | 56a59ba57b98682de8d4d97de940dab6b092deddc0e275b41385cf8ac2160547 |
| Stacked BGR frames before encoding | 33bc9dae1522a892d9f27f8c9fe025fc10f15c28f31a3c97ef6f9edd40e8aaaa |
| street.mp4 | cee4fc0e2768065a23475540d434b379241eab53535feb87000694702ff38173 |
| survey.json | 39bbbef73a17c4b57e09cbaae9fa87056776771e0cbbcd581129f58fe2a40e9f |

## Reference and uncertainty

The reference uses the released stereo views, the roster and manually interpreted visual measurements in solution/landmarks.json. Each entry is [measurement frame, left pixel u, left pixel v, approximate long-axis azimuth in degrees from +Z toward +X, surface type]. These readings came from examining the images with access to the source records. Several cues were re-examined when nearby vehicles crossed the patch. The annotations are not mounted in the solver workspace.

For end views, use the central feature near the front or rear bumper. For P04 use the exposed lamp, allowing for its lateral offset. For P09 and P25 the flank is visible. For the broadside SUV P14 use its approximate silhouette span, pixels 344–636, since reflections confuse stereo matches in the windows. Approximate heading can be checked against the wheel line, side receding edges, bumper symmetry and the relative direction of neighboring cars. Matching generic windows at the marked sightings does not provide this interpretation.

The reference measures disparity near those features in several windows, transfers the bodies by bidirectional visual odometry on the stereo stream and enumerates the extrema of the strip width in each section under every local deletion pattern. Within 10 cm of the estimated maximum bottleneck, it prefers the greatest total width. This is a solver heuristic and carries no additional credit. The two leading predicted minima are 4.672 and 4.633 m. The latter overestimates G when P28 is moved instead of P14, a genuine weakness of the silhouette approximation. It uses neither the official poses nor the hidden optimum in these calculations.

At a landmark range of 8–10 m the nominal product of focal length and baseline is about 384 px m. One pixel in disparity changes depth by about 0.17–0.26 m. At a lateral offset of 5 m, the corresponding X change is about 0.10–0.13 m. A slope of 0.65 converts up to another 0.17 m of that depth error into a support displacement. The actual photographed bumper, estimated heading and camera transfer add uncertainty. Two-degree rotation uncertainty over a 2.4 m half-length alone contributes about 0.08 m. Individual measurement errors can exceed these estimates. The retained width tolerance of 0.55 m accounts for error in both supports. Taking the minimum can amplify neither a common error bound nor the number of tolerances.

The native reference selects the best triple and predicts 4.672 m, compared with 4.699 m in the survey. The solver was developed with access to survey results. The P34 landmark at frame 74 was moved away from a foreground occluder to the rear window before this revision. All twelve nonvisual rules in roster.py fail to select either competitive triple. These controls vary the direction of sorting by ID, length, width, area, frequency or the product of area and frequency. They do not rule out every prior. The [historical replay](history/README.md) projects earlier plans onto the reduced response using their smallest estimated width. Both projections pass.

## Current offline evaluation

[Two independent attempts on this instruction](pilot/README.md) include raw responses, scores, diagnostics and a replay script.
