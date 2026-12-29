# Reconstruct the play from two separated coordinate channels

## Solvability Reason

Each run has a distinctive sequence of stops, cuts and changes of pace.
Use the pitch lines and center circle to estimate ground positions in
the curved panorama. Track each runner across the turnover and through
the midfield overlaps. Compare motion along and across the pitch with
the first and second sheet respectively, removing a separate unknown
starting position on each axis. Use kit colors for team membership and
a one-to-one assignment within each team. Follow the ball for the
[throw, redirection, passes and shot](contacts.jpg). The worked
observations give a unique minimum for each of the four assignments.
All ten action marks have a unique nearest player of the specified team.

The measurements and action labels come from the original
[SoccerTrack v2](https://atomscott.github.io/SoccerTrack-v2/) release.
The [blind trials](pilot/README.md) use just the prompt and the MP4.
The worked example uses tracks reviewed with Codex and source data.
It does not establish how reliably a new reader can extract those tracks.

## What determines the answer

The authors provide synchronized panoramic video, Game State
Reconstruction (GSR) player trajectories and Ball Action Spotting
(BAS) annotations. We used their public match demonstration, game
117093, first half, from the throw-in through the shot. The event
overlay, teams and visible play agree with the source event order.
The GSR file supplies a persistent player ID and bottom-center
position in pitch coordinates for every frame. The BAS file identifies
the team, player and action category. Both annotate the same match.
They predate the task and need not be statistically independent.

Source frames 200–704 inclusive become movie frames 150–654 at
25 frames/s. The thrower has the ball in hand at the beginning. The
ball is already traveling toward goal when the clip ends. The start
and stop were chosen for a single uninterrupted sequence. We kept
every outfielder and every release. No observations were selected
based on blind trial errors. A total of 10,100 original GSR player
records cover these 505 frames. The GSR image index after prefix 3903
and the BAS frame field are one-based. The original frame corresponding
to each chart dot is 200 + 25k, k from 0 through 20.

For all 20 players, [the excerpt](record.json) includes the 21 measured
locations and all 13 events in the interval. Subtract each player's
initial coordinate from each subsequent observation. The measurement
grid is typically 1.05 m along and 0.68 m across the field. Display X
and Y in separate independently shuffled orders within each team.
The same starting location or finishing location cannot be looked up
in either sheet. The shared GSR player ID determines the correct pair.
Join each BAS event to that ID and keep the throw-in, passes, high
passes and shot. Exclude all three DRIVE labels. In particular the
white interception counts as one redirection, independent of whether
it was intentional. No release time, contact type, distance or jersey
number is graded.

## Checking the action sequence

Movie frames below are zero-based visual landmarks within a few frames
of contact. See [the contact sheet](contacts.jpg), five views per row.

| Frame | Letter | What to follow |
| ---: | --- | --- |
| 157 | I | Blue 21 releases the throw from the near touchline. |
| 230 | D | Blue 15 takes the ball upfield and lifts it past a challenge. |
| 286 | R | The descending ball changes direction at white 29's head. Blue 7 is behind him. |
| 367 | H | After recovering the ball, blue 18 passes left under pressure. |
| 388 | B | The runner on the left sends it diagonally toward midfield. |
| 405 | F | The runner near the center arc redirects the ball through the overlap. |
| 430 | A | Blue 9 reaches across the ball to pass back. |
| 455 | H | Blue 18 sends a long diagonal toward the far touchline. |
| 565 | E | After advancing along the far side the receiver sends the ball forward. |
| 649 | A | Blue 9 shoots past a defender going to ground. |

Check the two players around the white header against their different
kits and depths. Blue 7 is running behind white 29.
At the later midfield exchange, use the white arc and the changes in
ball direction to distinguish the redirection from supporting runs.
Blue 36 is briefly hidden near the lower edge. The wide run before
and after the graphic and the movements of the other nine blue players
constrain that assignment. The shot and fourth post-turnover pass
come from the same player. A replay that simply assumes ten different
actors will be wrong.

## Scope of the replay

The [reference program](../solution/solve.py) reads 840 chart dots
directly from the video by column and color in the labeled grid.
The labels are printed in normal reading order. Seventeen landmarks
from the halfway line, center circle, corners, goals and penalty
areas constrain an approximate panoramic camera model. Its horizontal
coordinate depends on bearing. Vertical displacement depends on
elevation, with a correction for bearing. The fit uses no player
positions or answer-dependent camera adjustments.

[Blue](../solution/blue.csv) and [white](../solution/white.csv) are
visual estimates of ground points, in movie pixels from upper left.
Rows encode the same runner at 15 instants. The observations are in an
arbitrary order without chart labels, starting field coordinates or
source IDs. The 295 visible estimates were reviewed with access to
GSR records. Five observations behind the removed graphic are blank.
The [action marks](../solution/touches.csv) are visual estimates of
ball locations, aided by BAS. The BAS clock and visible contact can
differ by a few frames. For example the throw is still developing at
frame 157. The replay uses the closest available marked view for
each action. For the aerial contacts use the head, trajectory and team
color to check the choice, not the ground distance alone.

Given the marked paths, check local kit pixels, project onto the pitch,
then interpolate each sheet at the 14 marked times within the measurement
window. The last view is used for identity checks only. The cost of
a pairing is the standard deviation of projected position minus chart
displacement over the visible times. Subtracting the mean removes the
unknown starting coordinate. Minimize total cost separately within
each team and axis. Join the two labels assigned to each run and use
the nearest eligible marked runner to read out the play. The marks
encode substantial tracking work. Checking for kit pixels
alone does not prove continuity. The oracle is a worked reconstruction,
not an autonomous tracker. The grading labels are derived separately
from the original records.

## Robustness and shortcuts

[The diagnostic](stress.py) forbids each chosen edge in turn. The
best alternatives increase summed residuals by 1.694, 1.156, 1.783
and 1.548 m for blue X, blue Y, white X and white Y. Removing any
one landmark or any one in-range marked view preserves the assignments.
Adding independent uniform errors to each observed pixel coordinate
gives the same four assignments in 300/300 runs at ±3 px, 299/300
at ±5 px and 275/300 at ±10 px. These are conditional on using
the correct tracks. They do not bound human tracking error.

At the first and last in-range marked views, even when given aligned
identities across those views and the fitted projection, displacement
matching recovered 5/20 pairs. Across all 36 pairs of fully marked
views, it recovered 2–13 with median 6. Matching the charts directly
by positive or negative correlation of positions, changes and second
differences, with and without absolute values, recovered 1–5 pairs
in 12 configurations. None of these controls observes possession.
They are diagnostics on restricted inputs, not full solver failures.

Uniform within-team pairing has success probability 1/(10!)² even
before the play is graded. The prompt supplies no order or individual
chart values. The solver receives no audio, metadata table, paths,
calibration, player coordinates or event times outside the MP4.

A previous local draft used start and end formation boards and a shorter
six-pass attack. Two full GPT-6 readers solved it. One reader given
only the formation boards still paired 18/20 players. That design was
retired. This version removes all starting positions, separates the
axes and includes the throw-in, opponent's touch and turnover.
[PR 215](https://github.com/vision-last-exam/vision-last-exam/pull/215)
uses offside geometry. [PR 307](https://github.com/vision-last-exam/vision-last-exam/pull/307)
tracks cyclists. Here split field displacements must also be bound to
ball actions through panoramic projection. IDs and team membership
alone do not recover the paired signals or the sequence of possession.

## Reproduction

Install Python 3 with NumPy, SciPy and OpenCV, plus FFmpeg with libx264.
From the task root, check the internal source excerpt and key, evaluate
the controls and regenerate the contact sheet.

```sh
python3 -B authoring/verify.py
python3 -B authoring/stress.py
python3 -B authoring/contacts.py
```

For an independent source check obtain the original
[demo](https://atomscott.github.io/SoccerTrack-v2/assets/demo-gsr_and_bas.mp4),
[game state file](https://drive.google.com/file/d/18fRzxM5vEExz0WXOxVqGoOIPeEEFaur2/view)
and [action file](https://drive.google.com/file/d/1IkpBlr7-i8C0CxrGzq0r4CJ44Yiazf4v/view).
The game state file may be replaced by its inclusive byte range
33300000–56500000. Hashes are checked before use. The full check
verifies every chart sample, matches each event and checks the
visual points against the corresponding field records. Median errors
were 1.56 and 1.71 m for blue and white, with maxima 5.85 and 4.43 m.
None of the marked frames has a lower-cost reassignment within team.

```sh
python3 -B authoring/verify.py 117093_1st.json 117093_12_class_events.json demo-gsr_and_bas.mp4
python3 -B authoring/build.py demo-gsr_and_bas.mp4 /tmp/rebuilt.mp4
```

The authors describe consent and ethical review in the
[dataset license](https://github.com/AtomScott/SoccerTrack-v2/blob/main/LICENSE-DATA).
We retained distant partial faces in the public wide shot to preserve
the players, aerial contact and ball path. The task uses anonymous
movement within a single event. Cropping the panorama and covering
the tactical graphic and event text retains the camera geometry
in the remaining area. See [attribution](../NOTICE).
