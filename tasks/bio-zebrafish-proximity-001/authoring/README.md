# Reconstructing the zebrafish encounters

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
| [Packaged clip](../environment/assets/input.mp4) | `605f5c755527311aa74529342b59906ba333ac92f75d561031d0165c81c81b02` |

From the 2704 × 760 side-by-side preview, take one-based frames 688–867 inclusive.
In zero-based, half-open pixel coordinates, crop overhead x 1722–2282, y 438–744
and front x 207–1104, y 168–658. Resize both to 1088 × 594 with cubic interpolation.
Apply the same clipped linear transform `(value - 154) * 1.46 + 164` to each channel.
Stack at (16, 73) and (16, 744) on a 1120 × 1404 canvas, retaining camera orientation.
The Chinese captions identify the views, scale, playback speed and opening freeze.
The bars span 171 and 166 pixels. Add a 48-frame labeled freeze, then display each
60 Hz sample twice at 24 fps for fivefold slow motion. Encode as silent H.264.

## Independent check

From the task directory, run the first command with Python and NumPy.
The optional second command also checks local copies of both upstream files with
OpenCV. Neither command uses the network. Keep Python assertions enabled.

```sh
python3 authoring/verify.py
python3 authoring/verify.py --labels 3DZeF20Lables.zip --raw ZebraFish-04-raw.mp4
```

The source check compares the CSV byte for byte against the filtered archive and
checks all 720 moving panels against the transformed video. The largest measured
mean absolute channel error per panel was 1.539 on a 255-point scale after encoding.
The [CSV](heads.csv) contains one-based columns 1–7, 13–14, 12 and 19 from
`3DZeF20Lables/train/ZebraFish-04/gt/gt.txt`, with a header and LF line endings.
It includes three extra frames at each end for timing tests only.
Track IDs 1, 2, 3, 4, 5 are labeled C, A, E, D, B in the opening frame.

The [paper, sections 3.1–3.2](https://arxiv.org/pdf/2006.08466), describes the
synchronization, head annotation and stereo triangulation. The research team
estimated head positions during occlusions. This is an independent published
reconstruction with finite precision. The verifier uses all 180 source samples.
For every pair it minimizes the Euclidean norm of the XYZ difference in cm.
At the minimum it orders the heads by increasing z, which increases downward
(front-view y correlation 0.9952). No distance is rounded before classification.

| Pair | Minimum, cm | Source frame | Shallower if qualified | Minimum from video oracle, cm |
|---|---:|---:|:---:|---:|
| AB | 7.259 | 688 | — | 6.92 |
| AC | 7.171 | 688 | — | 6.51 |
| AD | 11.746 | 690 | — | 11.61 |
| AE | 10.447 | 688 | — | 10.53 |
| BC | 1.479 | 797 | B | 1.66 |
| BD | 4.942 | 703 | — | 5.00 |
| BE | 4.911 | 867 | — | 4.71 |
| CD | 2.053 | 745 | D | 2.40 |
| CE | 2.606 | 714 | E | 2.92 |
| DE | 1.213 | 855 | D | 1.32 |

## Solvability

The opening head markers establish identities, and continuous motion and turns
resolve the corresponding front-view tracks. Measure horizontal displacement
in the overhead panel and vertical separation in the simultaneous front panel
using their respective bars. Combine them in quadrature and read the shallower
head at each pair's minimum. The reference minima lie at least 0.91 cm from
the cutoff, and every qualifying pair has a depth gap of at least 0.836 cm
at its minimum with the same order throughout samples less than 0.30 cm above it.

The [video oracle](../solution/solve.py) uses nine sets of manually matched head
landmarks, including readings from an earlier blind pilot and additional readings
from the movie. It measures the yellow tick spacing, tracks patches both ways
between landmarks and blends the estimated positions on each distinct recorded
frame. This depends on visual identity decisions, especially when E turns below D
at the right wall. The oracle never reads the annotation CSV or the test answer.
Its approximate minima in the table may vary slightly with the decoder.

## Controls and limitations

- **Single views.** Applying the 4 cm rule to projected distances adds AC and BE
  overhead, BD and BE in front. BE's closest front projection occurs at the
  beginning, its closest overhead projection at the end. Intersecting these
  clip-wide lists keeps a false positive.
- **Simpler two-view rule.** With the correct 2D head identities, minimizing the
  larger of the two projected distances in each simultaneous frame also recovers
  the directed set. Reading depth at the first simultaneous hit reverses one
  pair. Full camera calibration is unnecessary here.
- **Scale and timing.** The projected checks use original 2704 × 1520 annotation
  pixels. The combined estimate passes for every stride from 1 to 6 and every
  phase at all nine combinations of overhead 40/44/48 and front 57/63/69 px/cm
  (189 checks). At nominal 44/63, every phase of stride 30 also passes.
  Separately, shifting front annotations by −3 through +3 samples preserves the
  answer. An earlier spot check against the [full image archive](https://motchallenge.net/data/3DZeF20.zip)
  found the closest preview match at the nominal frame for 60/60 overhead and
  40/59 front images. The remaining 19 front images matched an adjacent frame
  best and one scheduled front image was unavailable. These are sensitivity
  checks with known identities, independent of the pixel oracle.
- **Occlusion.** Excluding all frames with either fish flagged in either view
  removes the CE and DE encounters. A flag can reflect overlapping bodies even
  when the heads remain separable. Recheck the turns around output frames 100
  and 372 (zero-based) when assessing the depth order.
- **Selection.** Candidate windows in sequences 02 and 04 and thresholds from
  3 to 5 cm were compared using opening separation, visibility, encounter counts,
  threshold margins and misleading projections. Selection preceded the pixel
  oracle. Performance on this chosen interval cannot estimate general difficulty.

## Position and guessing

D03 Life Sciences & Agri-Food, III. Super-Decoding. The existing
[bio-shoal-align-001](https://github.com/vision-last-exam/vision-last-exam/blob/main/tasks/bio-shoal-align-001/instruction.md)
uses [ZebraFish-08](https://github.com/vision-last-exam/vision-last-exam/blob/main/tasks/bio-shoal-align-001/task.toml)
to pair clips and recover synchronization. Here synchronization is given, and
spatial separation and depth order are scored. [PR 240](https://github.com/vision-last-exam/vision-last-exam/pull/240)
also concerns identity tracking. The shared dataset family merits review.

A uniform guess over all three states per pair has 1 chance in 59,049. Even
given the number of encounters, uniformly choosing four of ten and guessing
directions yields 1 in 3,360. A guesser who knows the entire directed graph
up to relabeling has 1 in 120 under a uniform label permutation, since its five
vertices have distinct (in-degree, out-degree) pairs. These are explicit guessing
models. This single clip retains its pilot labels and makes no claim that real
encounters are independent or that labels were freshly randomized.

## Packaged-input pilot

[Setup, input hashes, observed scores and limitations](pilot/README.md).
