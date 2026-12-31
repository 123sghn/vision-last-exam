# Locate one missing microscope field from fibre arcs across unobserved strips

[PR #527](https://github.com/vision-last-exam/vision-last-exam/pull/527) also uses missing strips, but provides two corner seeds and asks for the placement and orientation of fluorescence tiles. [PR #575](https://github.com/vision-last-exam/vision-last-exam/pull/575) groups grains in overlapping strips. Here all fields have known orientation, no seed is supplied, and the technician needs a single missing stage position. A solver can place some fields incorrectly and still locate the vacancy. The key ambiguity is whether two visible arcs belong to a single fibre or to two fibres in near contact.

[Salling et al.](https://doi.org/10.5281/zenodo.5483719), CC BY 4.0. Original SEM fields from UD-sample2.zip. The answer uses stage positions from the original hardware headers, including the missing exposure. Earlier local versions asked for a displacement between two surviving fields. Both models solved those versions. This task withholds one field and contains no named landmarks.

Fit the short fibre arcs at the field edges, allowing their centres to lie outside the images. A section spanning the gap and two separate, nearly touching fibres can give similar curves, so compare both hypotheses and test whether neighbouring fields agree around closed loops. The winning layout identifies one vacancy and retains it under all eight tested parameter changes. The closest of 3,840 local alternatives moves one field across the grid, but all four proposed seams fail an independent check on the withheld margins.

## How the site was drawn

The survey block covers indices 23 through 31 on each axis. The draw excluded the start site of a previous experiment, leaving 48 possible interior vacancies. The draw preceded gap recovery and a new shuffle of all surviving fields. The start is not identified in the new version. A constant guess has a chance of at most 1/48 under that draw. The file selection.json contains the assignment in first-index-major order. Zero denotes the withheld site. The field named `hole` records the zero-based index in an earlier shuffled list. The `home` field records the surviving label for the earlier start. Only the zero in `order` locates the omitted scan in acquisition order.

Run `python3 authoring/recompute.py DIR` on the directory of BMP files and headers. Convert stage x to the rightward specimen axis by negation. Subtract the minimum on each axis and divide by the 90 micrometre stage pitch. The missing exposure, Snap_24_29, belongs at column 2, row 7. In the original uncropped margins all 144 neighbouring pairs have template correlations above 0.85, including seams to the omitted site. Those margins never reach the solver.

## Measurements and sensitivity

The original field is 1024 pixels across. Keep the middle 736 pixels along both dimensions and average non-overlapping two-by-two squares to obtain 368 by 368. At the nominal survey scale each new field covers 71.875 micrometres. The stage pitch is about 90 micrometres. The missing 18.125 micrometres between fields is comparable to a fibre diameter. The same missing site was retained throughout. Earlier versions with 78.1 and 75.0 micrometre fields were independently solved in every trial. The camera sampling is slightly anisotropic. The original overlap measurements are useful for checking this assumption.

The solution gets the pitch in pixels from the physical scales and estimates the transverse drift from the collection. Use gradient votes to locate circular sections and fit short arcs using a weak radius prior. For each pair, compare the cost of continuing the same fibre with that of two distinct sections. The latter are often close to touching. Treating tiny caps as precise measurements leads to spurious collisions, for instance at the edge joining fields 2 and 39. Form candidate grids from local square consistency. Reassign groups of uncertain fields and retain the best complete layout under the model allowing more radial uncertainty for shorter arcs. The program uses only the supplied fields. Development involved access to all of the original images and positions.

## Competing placements

Run `python3 authoring/check_seams.py DIR`. The first assembly with the simpler contact model places just 63 of 80 fields correctly, giving column 2, row 5. Group reassignments recover all 80. Enumerating the 3,840 alternatives moving the hole and one or two images, the closest rival moves field 52 from column 8 to column 2 in row 7. It scores 654.83 against 663.01. The four new adjacencies have correlations between 0.054 and 0.356 on the original overlapping margins. The corresponding true adjacencies score 0.981 to 0.985. The check uses the margins removed from the task. It establishes a local margin, with no guarantee of exhaustive global optimality.

## Leave-one-field-out check

Run `python3 authoring/replay.py DIR` on the same directory. The four pairs of columns following the zero-based site are exact-site success and number of correctly placed fields for the combined result, uncertainty-aware search, fixed uncertainty search and initial fixed uncertainty assembly. Across all 49 interior sites, the two contact models recover 47 and 39 vacancies respectively after reassignment. Combining their proposals recovers all 49. One vacancy at the grid centre is recovered with only 56 of the 80 photos correctly placed. These repeated trials use the same material and share nearly every photo. They do not predict performance on other samples. The independently measured stage positions define the answer in every case.

## Can the unmodified edges identify the vacancy?

Run `python3 authoring/check_shortcuts.py` from the task root. Correlating each facing strip with the measured transverse drift gives no correct site in twelve tests covering grayscale, thresholded masks and gradients at widths of 1, 4, 12 and 30 pixels. In a common placement search with fitted arcs, removing the near-contact reward or the interpenetration penalty, or both, also misses. Using both terms recovers all 80 positions. Six permutations of the input order give the same vacancy with the complete solver. These are comparisons on one specimen. There is no credit condition on the number of reconstructed fields.

## Replaying the disputed layout

Run `python3 authoring/check_trial.py DIR` with the raw BMP directory. The file trial_A.json records the first GPT-6 attempt's final proposed rows and only the adjacency scores needed to compare that proposal with the measured layout. A zero denotes the vacancy. Each edge record gives the axis (0 right, 1 down), the starting and ending labels, and the saved weight. The failed proposal scores −381.189 under its own objective. The recorded arrangement scores −142.847, so a higher-scoring feasible arrangement existed. The script then checks both sets of proposed neighbours directly on the instrument overlap strips withheld from the task. The stage headers define the true layout. The saved weights play no role in grading.

## Offline inspection

From the task root, run `python3 authoring/inspect_grid.py > review.svg` and open the SVG in a browser. The recovered placement uses the measured transverse drift and shows the inferred vacancy in yellow.

## Frontier model self-evaluation

3 of 4 independent attempts passed. Each Codex session received only the instructions and assets in its own network-denied workspace. Python code execution was enabled and web search was disabled by instruction (`web_search = 0`). The models belong to the same family. One earlier session ended without submitting an answer and is excluded. A paused session that resumed in the same workspace without feedback counts as a single attempt.

- GPT-6 Astra, run 1, reward 0. Fitted 1,165 fibre boundaries with a median error of 0.321 pixels. Used cross-gap correspondence, exclusion of overlapping fibres, loop consistency, covariance weighting and multi-start layout search. The selected vacancy recurred but eight adjacencies remained weak.
- GPT-6.2 Astra, run 1, reward 1. Matched fibre boundaries and assembled all 80 fields. Column 2, row 7 had the lowest cost among 49 interior sites by 18.64 score units. Three scoring variants preserved the placement.
- GPT-6 Astra, run 2, reward 1. Estimated the distribution of gaps between fibres within images and modelled near-tangencies across the missing strips. Used block moves and simulated annealing. A second fit with a radius prior on short arcs retained the same layout and vacancy.
- GPT-6.2 Astra, run 2, reward 1. Estimated fibre centres and radii from arcs. Reconstructed a grid using both single-fibre continuation and separation of distinct fibres. All 80 fields were used once, and rearrangements around the perimeter left the vacancy unchanged.

The first GPT-6 run preserved 57 of the 140 true neighbour pairs. For the 83 disputed adjacencies, independent correlations on the withheld instrument margins are at most 0.637 for the submitted arrangement and at least 0.953 for the recorded arrangement. Its own saved scoring function rates the recorded layout higher. This failure occurred during the global search. Compare the two layouts with `authoring/check_trial.py`. The second GPT-6 session fitted near-tangencies using within-image statistics and recovered all 80 fields, even though only the vacancy is graded. The second GPT-6.2 run independently reproduced the full arrangement.
