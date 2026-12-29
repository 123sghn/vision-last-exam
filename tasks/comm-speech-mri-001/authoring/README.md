# Read the silent narrator

## Solvability Reason

In each 225-frame excerpt, follow the lips at the left, the tongue
below the dark arch and the soft palate at upper right. Align repeated
movements across excerpts, then compare the gestures on either side
with the words on each card. The most similar quartet over the first
100 frames shares “the north wind”, and in 20 the narrowing near local
frame 109 leads into the rounded vowel of “blew”. Each phrase is used
once, and the worked decoder using an independent first reading as
calibration has a unique minimum-cost assignment.

## What is available

Solvers receive only the card list, directions and one silent movie
from a single speaker's second readings. No pronunciation examples,
speaker metadata, source order or other recording is included in
the workspace. [Source checks](source/SOURCE.md) recover all 24
matches from the raw recordings and experiment slides. We checked
the audio before removing it. The answer is independent of both
the reference decoder and the [blind trials](pilot/README.md).

This task asks for connected English phrases from internal motion.
The frozen lipreading tasks use external views. [PR 356](https://github.com/vision-last-exam/vision-last-exam/pull/356)
has audio correspondence with USC-TIMIT. Here the original sound
is unavailable and seeing a mouth posture leaves the preceding and
following gestures unresolved. An earlier local prototype used
isolated, symmetric vowel-consonant-vowel clips. A still-frame control
could solve that prototype. Those clips, trials and answer format
do not occur in this task.

## Reading from the movie alone

[gestures.py](gestures.py) reproduces two guided comparisons with
no first-take measurements, original files or key. We chose the checks
after inspecting the answer. These comparisons are evidence about
the signals and do not by themselves decode the whole task.

1. Compare the opening gestures of all 10,626 groups of four. After
   local temporal centering, add the six pairwise time-warping costs
   for each group. The closest quartet is 01, 17, 20, 22 for every
   tested prefix from 60 through 160 frames in steps of ten.
   They share tongue-tip movement, lip narrowing and a nasal gesture.
   The script has only one three-word prefix repeated four times.
   With longer windows the different endings break the match.
2. For “pants look”, search for lip narrowing, then soft-palate
   lowering and then a rear tongue rise. Compare motion in short
   neighborhoods aligned to that first narrowing in each of the
   other 20 clips. The closest two are 08 and 21 at frames 50 and 67.
   Their RMS mismatch of 18.59 barely beats 10 and 14 at 18.64.
   The extra late lip narrowing in 08 fits the end of “cheap”.
   The shared movement alone would be weak evidence.

### Visual audit

These are guided observations, made with the source available.
Local indices start at zero. Absolute frame = 225 × (excerpt − 1)
+ local index. The contact sheets sample ten frames each. Inspect the
movie around the stated locations for direction and timing. The
physiological landmarks are approximate, and several adjacent sounds
may contribute to one movement.

[Repeated phrases](strip-1.jpg)

| Excerpt | Card | Contrast |
| --- | --- | --- |
| 01 | S | After “wind”, additional lowering around the soft palate near 115 and 161 fits “and the sun”. |
| 17 | X | Look for the extra rounding after “wind” near 84 and a later labial gesture near 166 in “obliged”. |
| 20 | D | Lip narrowing near 109 releases into sustained rounding, then a wide opening for “as hard”. |
| 22 | E | A rear tongue rise near 100 precedes a lip closure near 138, then another near 187 in the following “attempt”. |
| 08 | H | The shared “pants look” motion is followed by continuing tongue activity and a sharp lip narrowing near 167. |
| 21 | M | Compare with 08. The tongue rises at the back near 118. The later “great” has no comparable late lip closure. |

[Second strip](strip-2.jpg)

| Excerpt | Card | Contrast |
| --- | --- | --- |
| 02 | Q | Repeated front tongue rises near 82, 133 and 180 with no strong intervening bilabial closure. |
| 03 | W | Closely spaced lip gestures near 87 and 113, then a rear tongue rise around 155 in “colors”. |
| 04 | U | The back of the tongue rises near 116 and again around 145 as the rounded “cloak” moves into “off”. |
| 05 | C | Strong sequence at 35, 73 and 120. Palate lowering near the first and last helps distinguish “more” on both sides of “blew”. |
| 06 | A | Early lip narrowing near 31, a long interruption, then lip movement near 137 before the rear closure around 196. |
| 07 | K | Watch the lip gestures near 79 and 115 and the soft-palate lowering near 97 and 181. |

[Third strip](strip-3.jpg)

| Excerpt | Card | Contrast |
| --- | --- | --- |
| 09 | B | Rounding near 67, a nasal movement near 81, then tongue activity around 117–146. |
| 10 | T | Early rounding near 10 and a much later lip closure near 121 leading into “plays”. |
| 11 | N | Multiple lip gestures at 68–133 with a rear tongue rise near 170. Compare the fewer labial gestures in 04. |
| 12 | V | Narrowing near 88 and nasal movement near 110 lead into the back tongue rise near 123 for “grandfather”. |
| 13 | R | Early “people” has closely spaced lip gestures, then another near 80 and a nasal interval near 104. |
| 14 | O | Early rounding, tongue rise near 52, then a narrowing near 100 and a nasal movement near 112 in “open”. |

[Fourth strip](strip-4.jpg)

| Excerpt | Card | Contrast |
| --- | --- | --- |
| 15 | J | An early labial event near 18, a rear tongue rise near 51 and further nasal movement around 166. |
| 16 | L | Four pronounced lip gestures near 45, 84, 131 and 162 across “prism”, “form” and “rainbow”. |
| 18 | F | Rear tongue rises near 132 and later movements toward “coat”, following the labial gesture near 105. |
| 19 | G | Compare the pause after “banana oil” around 75–104 with 12, which keeps moving. Look for “grandfather” after the pause. |
| 23 | P | Labial events near 80 and 117 and a late lowering near 166 in “missing”. |
| 24 | I | Two early labial events near 45 and 81 precede the back tongue rise near 123, then rounding near 176. |

Two readers of a draft identified “grandfather” in 19. This led to
a [correction to the card wording](source/SOURCE.md) for G and O
and fresh trials. No excerpts, permutations or key entries changed. Compare
75–89 and 90–104 separately. Use columns 4–47 and rows 6–33 of the
52 × 42 image and average each five frames. The RMS change between
successive averages within each interval is 3.87 and 5.89 gray levels
in 19, against 11.82 and 7.90 in 12. This supports a period of reduced
movement. The [source audio check](source/SOURCE.md) identifies what
was said on either side of it.

Individual cues are nonunique. The observations do not establish that
an arbitrary utterance can be transcribed from one midline section.

## Worked decoder and its limits

[read.py](../solution/read.py) uses a separate set of articulated
examples from the **first** reading of the same six passages. These
examples give the oracle an advantage unavailable in the solver
workspace. [first-take.csv](../solution/first-take.csv) contains 45
time steps by 77 regional measurements per card in alphabetical
order. The [calibration script](calibrate.py) never uses the test
video or key. Timing marks from the first reading were chosen by
listening to that performance. We fixed all cuts beforehand and
kept the first decoder configuration. The windows overlap corresponding
passages but do not necessarily span identical words, particularly G.

Reduce each magnified scan to the original 52 × 42 grid. Average
4 × 4 regions over five frames in columns 4–47, rows 6–33. Remove
the temporal mean for each region, round to integers, and compare
the two sets of lip, tongue and airway trajectories by monotone
dynamic time warping with Euclidean distances. Pair the clips and
cards by minimum total cost. Local nearest matches recover 23/24.
The global optimum recovers 24/24 and costs 102,461. The next
assignment exchanges 12 and 19 and costs 104,553. This is a
uniqueness result conditional on the calibration and metric.

### Controls

[controls.py](controls.py) measures both shortcuts and the effect
of the privileged first-take information. The following results are
diagnostics, separate from the blind trials.

* Even supplying the correct source block for every excerpt and the
  true script order within each block, joining excerpts by head drift
  or boundary similarity reached at most 19/24 in 384 configurations.
  Time-mean images reached 17/24. The correct order may be more
  recoverable using other nonlinguistic clues.
* Given the labeled first-take bank, choosing a single movie frame
  per excerpt and a single reference block per card reached at most
  12/24 over all 225 × 45 shared index choices. The median was 1/24.
  Regional motion summaries reached 22/24. Reversing the sequences
  yielded 2/24, and shuffling the 45 time steps within each excerpt
  reached at most 12/24 in 20 trials.
* With that same bank, using just tongue columns or posterior columns,
  leaving out any quarter in both takes, or shifting excerpts by
  ±5 or ±10 frames still solved the assignment. Thus someone with
  the actual first performances has a strong shortcut. The solver
  sees no such data. Uninformed uniform card matching gives 1/24!.

To run the local diagnostics with the same Python packages as the
solution, from the task root run these commands. Add `--sheets`
to the first to regenerate the contact sheets.

```sh
python3 -B authoring/gestures.py
python3 -B authoring/controls.py
```
