# Audit of the two ascents

## Source and construction

Anna Maschek and David Schedl, [The Way Up: A Dataset for Hold Usage Detection in Sport Climbing](https://doi.org/10.5281/zenodo.15196867), version 1.0.0, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [record](https://zenodo.org/records/15196867) describes bystander anonymization. The rear views can include partial profiles. Following a limb back to the shoulder or hip requires the climber's upper body in view. The task never asks for identification.

The original 25 fps recordings are `p1/green.mp4` and `p2a/green.mp4` inside [dataset.zip](https://zenodo.org/api/records/15196867/files/dataset.zip/content). The two subdirectories here contain their unmodified `green_routeAnnotation.json` hold boxes and `green_holdUsage.csv` limb, use and occlusion intervals. CSV line endings were normalized to LF. All three source file types share a frame and hold index convention. Original MP4 SHA-256 digests in panel order are

```
03597390ad79826fe3b908d51b0da690165f30a9e6a410e6be09934ddd77b5fa
1d1b5bc4ab943c33f2eb867ca82641f50bf60f2af1021664801461aeac5e2c23
```

Run from the task root with Python 3. The first command uses only the standard library and the included records. The second requires the external originals arranged as above under SOURCE, NumPy, OpenCV and FFmpeg with libx264. Codec versions can change the bytes of a rebuild.

```sh
python3 authoring/check.py
python3 authoring/render.py SOURCE /tmp/climbing-rebuild.mp4
```

The render registers the wall to the first image of each recording with SIFT and homographies, crops, rescales, removes audio and source metadata and places the views side by side. A 75-frame map shows a single random permutation of 15 selected hold IDs shared by the two panels. No rings cover the moving climbers. Action frame j from 0 through 1176 uses source index round(4706j/1176) on the left and 300 + round(1365j/1176) on the right. All frame indices here are zero-based.

## Solvability

The opening map fixes the wall locations for the moving footage in output frames 75–1251. Track a settling palm or toe back to its shoulder or hip over several frames, then log the first hand and each distinct foot at that location. For holds used first by hand and later by foot, sort the differences between those two first onsets within each panel. Every scored limb has at least 17 sampled frames outside its published occlusion intervals, and the minimum adjacent gaps between resampled intervals are 25 frames on the left and 42 on the right.

## Boundary checks and evidence

- The right clip starts with a left-hand grip on H. The previous right-hand grip ended at source frame 284. The left hand used H from 279 through 414 and emerges from occlusion by 294. Clipping the history to 300 changes the first hand and resets the interval. On the left, H is first gripped with the right hand.
- The right climber's first foot on H is obscured at source frames 484–507. Using the clear view at output frame 254 instead of the annotated onset still leaves H first in the ranking by 149 frames. No exact contact timestamp is scored.
- F shows both feet with a short overlap on the right. E also has overlapping foot use on the right around output frames 948–972. The left climber returns to O with the same foot. K is a large hold used exclusively by a foot in each panel.
- `check.py` derives the answer from the dataset authors' use intervals. It checks that the projected rankings agree with the original intervals after clipping and that every required contact has unobstructed samples. These records describe observed use. They measure neither load nor pressure.
- The reference solution replays 46 reviewed contact observations from the rendered footage. The published intervals guided inspection of the contact neighborhoods. The script reads the actual marker letters and ring positions from the map, checks local change at each witness against a clear wall patch, joins observations to holds, deduplicates feet and computes both rankings. It uses task-specific limb observations. A change in pixels alone cannot establish a grip or an anatomical side. This oracle is separate from a blind solver test.

## Difficulty and shortcuts

This D07 task stresses II. Hyper-Capacity through repeated use of the same physical targets, changes of side, intermittent occlusion and a second ascent with a different contact history. [Table tennis spin](https://github.com/vision-last-exam/vision-last-exam/blob/main/tasks/sport-tt-spin-001/instruction.md) and [tennis landing prediction](https://github.com/vision-last-exam/vision-last-exam/blob/main/tasks/sport-tennis-serve-001/instruction.md) ask for ball dynamics. [Badminton contact localization](https://github.com/vision-last-exam/vision-last-exam/pull/29) concerns an event instant. Here the output depends on connecting separated contacts and retaining their limb identities.

Suppose a guesser knows all physical histories and their order but has no access to the randomized label map. Even the first two distinct labels of the longer ranking have 15 × 14 equally likely assignments under the uniform permutation. The full-pass probability under that assumption is at most 1/210, without multiplying correlated answers across panels. There are no auxiliary data files in the workspace.

Suppressing hands loses the presence and side of grasps, including the opposite first hands at H. Ordering left transfers by height, first grip or first step gives N H L O E G C instead of the measured delay order. On the right these simple orders do agree more closely with the result. A solver could tabulate events by careful replay, and the task has no demonstrated human ceiling or proven resistance to every automatic pose estimator. The choice of cut and holds was informed by the public use histories.

The final left-panel crossover was reviewed separately. The left shoe returns from C to A and stays planted. Track the right shoe from K, across the back of the planted leg in frames 1208–1209, to C in frames 1213–1215. See the [cropped sequence](crossover.png), read left to right in rows from frame 1186 through 1216 at steps of two. There is no mirror transform. The [alphabet sheet](../solution/glyphs.png) preserves the rasterization used for the opening labels to avoid differences between OpenCV versions. It contains no positions or contact values.

## Packaged-input pilot

[Setup, input hashes, observed scores and limitations](pilot/README.md).
