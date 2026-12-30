# A time-ordered circuit through the shoal

Reviewer material. Only the silent movie is copied into the solver's workspace.

## Evidence and attribution

Malte Pedersen, Joakim Bruslund Haurum, Stefan Hein Bengtson and Thomas B. Moeslund,
[3D-ZeF, CVPR 2020](https://arxiv.org/abs/2006.08466). We use
[MOTChallenge's 3D-ZeF20 archive](https://motchallenge.net/data/3D-ZeF20/),
sequence ZebraFish-04 in the training directory (VAL5 in the paper).
The adapted footage and extracted measurements retain
[CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/).
See [NOTICE](../NOTICE) for terms. Noncommercial use and share-alike requirements
need review before distribution through a benchmark.

| Input | SHA-256 |
|---|---|
| [Dual-camera preview](https://motchallenge.net/sequenceVideos/ZebraFish-04-raw.mp4) | `b3dc63a1168b012ddb3b9183ccad22f7a6532f829c1f987c90b058aae6d1b47c` |
| [Published annotations](https://motchallenge.net/data/3DZeF20Lables.zip) | `63c8de6423862297069c2daa9f1629f07cd89ec0c0384b57c97dadf2f63bf6f3` |
| [Packaged clip](../environment/assets/input.mp4) | `7d25af28c0421b7246a37b08921079fd63a6ae73a90d92fa90158f20e5bd0b7b` |


## Clip and identity key

The 2704 × 760 preview contains the front and overhead views side by side. Take one-based frames 386–795 inclusive. In zero-based, half-open pixel coordinates, crop overhead x [1642,2242), y [420,756) and front x [130,980), y [163,639). Resize each to 1050 × 588. Apply the clipped transform `(value - 154) * 1.46 + 164` per channel and stack at (15,62) and (15,718) without flipping either view. Scale bars are approximate, since depth affects magnification. A 36-frame freeze precedes 410 consecutive source frames played once each at 12 fps. The moving portion begins at zero-based task frame 36.

The initial overhead dots identify source tracks 1 through 5 as B, D, E, A, C. The full-resolution overhead and front projections are twice the preview coordinates within each view. The right half of the preview starts at x = 1352. The scale estimates are 44 and 63 native pixels per cm, giving bars of about 154 and 156 pixels after resizing. All projected heads stay within the selected crops.

## Independent reference

[The paper](https://arxiv.org/abs/2006.08466) describes annotation, synchronization and triangulation. [heads.csv](heads.csv) preserves 2,050 rows from the training labels including 3D head coordinates in cm, both projections and the two occlusion flags. The study estimates positions through occlusion. Flags occur in 334 overhead and 1,051 front rows. The 3D reconstruction has finite precision.

The verifier's answer was derived by searching all 120 permutations. For each order, start at the return leg and work backwards. For each admissible start frame either take the current window and advance at least 30 frames or skip one frame. Minimize the sum. The implementation in [verify.py](verify.py) records the best start of each suffix. The reference solution runs a separate forward calculation on tracked image coordinates.

| Leg | Source frames, inclusive | RMS distance in cm |
|---|---|---:|
| C to D | 497–526 | 3.40674 |
| D to A | 547–576 | 2.16878 |
| A to E | 619–648 | 1.44129 |
| E to B | 702–731 | 3.06707 |
| B to C | 766–795 | 3.12952 |

**CDAEB** wins at 13.21341 cm summed RMS. The runner-up, BCDAE, is a cyclic shift of the same route. Its return leg must occur at a different point in the film, and the best feasible total is 14.24247 cm. The gap of 1.02906 cm concerns whole circuits. The verifier scores only the ordered labels and never compares rounded distances. The winner stays the same with window lengths from 28 through 32. A uniform guess over orders has probability 1/120.

## Controls and limits

This segment was selected on the public training sequence after exploring different intervals and window lengths. Selection favored a separated winner, agreement with a two-view approximation and disagreement with simpler projection tests. The controls describe this instance only. They use the same time constraints and identity associations.

| Geometry | Winner | Gap to second in cm |
|---|---|---:|
| Published XYZ | CDAEB | 1.029 |
| Overhead alone | ECBDA | 0.524 |
| Front alone | EDCAB | 0.856 |
| Larger of the two projected distances per frame | BCDAE | 0.107 |
| Overhead plane plus vertical front displacement | CDAEB | 1.169 |

The last approximation and the exact answer agree without precise refraction correction. The [reference solver](../solution/solve.py) starts from six paired sets of 2D landmarks, rounded to a 12-pixel grid from the published image annotations at motion frames 0, 90, 180, 270, 360 and 409. These resolve identities at the anchors. They are absent from the solver workspace. Between anchors the program blends forward and backward optical flow on the actual movie. It obtains CDAEB at 13.965 cm, with about 0.461 cm to spare. The reference is a guided reconstruction. Both [blind trials](pilot/README.md) recovered the result from the video and prompt alone.

The 90-frame stride was chosen after comparing strides. Linear interpolation on those six sets alone gives BADCE. This shortcut can work given reliable identity matches at other strides. The sweep below includes all settings tested, with endpoints always kept. A check mark means the correct order.

| Strides | Linear | Optical flow |
|---|:---:|:---:|
| 15, 20, 25, 30, 40, 50, 60, 80, 100 | ✓ | ✓ |
| 70, 75, 85, 120 | × | × |
| 90 | × | ✓ |
| 150 | ✓ | × |

## Reproduction

Use Python 3 and NumPy from the task directory. For the full replay add OpenCV and local copies of the two upstream files. The optional rebuild needs FFmpeg with libx264. Encoding details may differ across versions. No command downloads material.

```sh
python3 authoring/verify.py
python3 authoring/verify.py --labels 3DZeF20Lables.zip --raw ZebraFish-04-raw.mp4 --flow
python3 authoring/rebuild.py ZebraFish-04-raw.mp4 rebuilt.mp4
```

The second command compares the CSV against the archive, the panels with all 410 source frames and the six rounded landmark sets with the solution. It then repeats the interpolation and tracking controls.
