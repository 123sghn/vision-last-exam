# Which side moved with stations 9, 14 and 18?

An image-only estimate that checks motion in both directions passes with **2.274 px RMS and 5.135 px maximum error** across 99 vectors. This diagnostic was developed after reviewing the buoy labels and the two attempts. It tests whether the images support the disputed choices. It cannot establish a unique attachment for any unseen buoy.

From the task directory run `python authoring/ice_audit.py --image authoring/ice_audit.png`. The optional figure requires Pillow. The script reuses map assignment, contrast enhancement and the first two tracking steps from the solution. It bypasses the hand-drawn boundary and reads the noon reference only for scoring.

![Upright B centers and two translations into C](ice_audit.png)

Each C crop shows where all three B centers would land under one candidate shift. Yellow marks the choices, blue the alternatives. The dark features near 9 and 14 appear in both C crops. Their proximity alone is inconclusive.

## How the check works

Pool 33 stations × five template radii (32, 48, 64, 80 and 96 px). Take the median shift around the densest group of B to C matches within 7 px. Exclude matches within 14 px of that median and repeat. The resulting shifts in upright pixels are **0 = (63, −110)** and **1 = (72, −89)**. The same two estimates emerge at all integer clustering radii from 2 through 9.

At each B center compare peak normalized correlations within ±7 px per axis of both shifts. Then center a template on each possible C endpoint and compare both reverse shifts back into B. A wrong endpoint can match a different patch of ice in B. Each entry below averages the correlation for shift 0 minus that for shift 1 over the five radii. A positive mean selects shift 0. The last column switches just that station and recomputes the array mean.

| Station | Forward | Reverse at C0 | Reverse at C1 | Mean | Choice | C error px | Swapped px |
|---|---:|---:|---:|---:|---:|---:|---:|
| 9 | −0.0015 | +0.0402 | +0.0140 | +0.0175 | 0 | 4.06 | 24.14 |
| 14 | −0.0365 | −0.0009 | −0.0340 | −0.0238 | 1 | 5.14 | 18.66 |
| 18 | −0.0066 | +0.0429 | +0.0213 | +0.0192 | 0 | 4.67 | 18.68 |

Only stations 3, 14, 25, 30 and 31 select shift 1. All 33 choices stay fixed when varying the search half-width from 3 through 10 px or dropping any one scoring radius with the shifts fixed. The three disputed choices survive all 25 integer offsets of the estimated B centers within ±2 px per axis. At ±3 px, station 9 changes for 3 of 49 offsets and station 14 for 1 of 49. The comparisons use overlapping image content, so the small margins are descriptive and give no independent confidence levels.

## Could a different acquisition time explain the shared miss?

Run `python authoring/time_check.py /path/to/C2020` on the same position archive. The script first reproduces the 99 noon vectors to the stated rounding precision. Then it uses measured positions at the two surrounding midnights and noon. All 33 stations have all three records at both base and C. Subtract the array mean again for each of the nine time pairs.

| Quantity at C, station 14 | Pixels |
|---|---:|
| Largest change from the noon vector | 6.315 |
| Smallest distance from the first blind prediction | 11.579 |
| Smallest distance from the second blind prediction | 13.173 |

Even the most favorable pair of times for the two predictions, midnight at the start of both dates, leaves each beyond the former 8 px cutoff. This is now a diagnostic only.

For a separate pooled check, vary the time on all four dates independently. Stations 25 and 15 lack the first midnight for A and B respectively. Use the same 31 complete stations in every comparison and recompute the mean and noon reference on that subset. Across all 81 time combinations the largest change of any single vector is 6.443 px. The worst pooled RMS over 93 vectors is 2.744 px. These rounded results hold for all eight ways of resolving three duplicate midnight records. The actual grader still uses all 33 stations at noon.

This post-trial check samples a common time per date. It cannot bound motion between samples, different acquisition times within a mosaic, or timing and tracking errors combined.
