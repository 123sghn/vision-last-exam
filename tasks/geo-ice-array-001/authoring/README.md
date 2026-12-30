# Ice motion from two observation systems

The images are [NASA EOSDIS GIBS](https://www.earthdata.nasa.gov/data/tools/worldview) Terra MODIS corrected reflectance, true color. The survey comes from the [International Arctic Buoy Programme](https://iabp.apl.uw.edu/data.html), University of Washington. We acknowledge the MOSAiC investigators and the contributing buoy operators. NASA imagery terms apply to the satellite layer. No NASA license is asserted for third-party measurements. Only derived survey coordinates, identifiers for reproducibility and summary displacements accompany the images.

## Recheck from the source

Save [C2020](https://iabp.apl.uw.edu/Data_Products/C/C2020) and [ArcticTable_2019.txt](https://iabp.apl.uw.edu/TABLES/ArcticTable_2019.txt) under those names in an empty directory. With Python, NumPy, OpenCV and Requests, run `python authoring/verify_source.py DIRECTORY --fetch-tiles`. The optional flag retrieves missing image tiles from the [polar WMTS service](https://gibs.earthdata.nasa.gov/wmts/epsg3413/best/1.0.0/WMTSCapabilities.xml). For offline replay, place the 45 original JPEGs beside the two tables and omit the flag. SHA256SUMS records this snapshot. The script compares every image pixel, station row, map code and displacement. An upstream reprocessing can change the snapshot.

Use 2020 days 108, 113, 115, 117 and 125. Project noon latitudes and longitudes using the ellipsoidal EPSG:3413 polar grid at zoom 5. Grid spacing is 256 projected metres and the projected pole lies at pixel (16383.5,16383.5). Subtract the same upper-left origin (18048,17088) on every date. Take every MOSAiC station present at noon on all five days within 329 pixels per axis of each daily integer median. Sort before shuffling with seed 8952. Retain all 33. A separate seed 503101 chooses sheet names and turns. Subtract each date's mean shift from the 33 base-relative shifts before rounding to six decimals.

## What the maps support

The daily composite and the noon samples can differ in time. The quantity being scored is the measured relative movement of the array. Removing the common shift helps with advection and timing. It cannot eliminate differential timing errors, cloud motion or rotation. Two endpoint measurements with roughly one pixel uncertainty per axis give roughly two pixels of radial RMS error in a difference. The 3-pixel RMS is an engineering allowance. After the initial trials, the separate maximum was removed to avoid a single-site veto. The RMS limit and every station remain unchanged. No claim is made for other dates.

Run `python authoring/controls.py` to reproduce `controls.json`. Five neighborhoods vote on each candidate date and rotation. The best aggregate correlation is 1.227 against 1.074 for the runner-up. All 144 legal arrangements are compared. A uniform arrangement guess has probability 1/144 before any vector is checked.

The sharpest test occurs at station 9 in C, counting from one. On the last image before opening, the dark lead bends at the station. In coordinates translated back by the array mean, the line runs through approximately (534,564), (544,596), (556,620) and (588,652). Broad templates can jump to the opposite bank. The reference traces the lead and rejects jumps inconsistent with the motion of neighboring patches on that bank.

| Method after map assignment | RMS px | Maximum px |
|---|---:|---:|
| No relative motion | 4.75 | 14.82 |
| Least-squares affine fit to the answers on each date | 3.11 | 11.36 |
| Median across five scales | 3.71 | 23.49 |
| Split-bank reconstruction | 2.14 | 5.07 |

Development included looking at the buoy records. Day 108 was moved to the public calibration pair after examining early tracking errors. On the earlier, centered version, five of 40 single-scale settings passed with known orientation. The final sheets retain a common fixed origin and hide order and orientation. Under the original stricter rule, after assignment, **three single-radius alternatives** (60, 65 and 66) also pass without the split. The trace was refined after inspecting a discrepancy at station 9. These are development checks on one event, not held-out validation. Under the pooled rule, 11 of the 28 single-radius settings in controls.json pass. These are related settings on one image set. A count within 8 px is retained only for diagnosis. See [the replay](history/README.md).

[#466](https://github.com/vision-last-exam/vision-last-exam/pull/466) studies global cross-modal alignment. [#323](https://github.com/vision-last-exam/vision-last-exam/pull/323) follows small visible vehicles. Here the instruments are unresolved and even an affine fit to their positions misses individual movements.

## Earlier trial and revised scoring

Both submitted attempts registered all maps and put 98/99 vectors within 8 px. Both missed C at station 14 under the former pointwise rule. Their pooled errors of 1.959 and 2.061 px both pass the revised rule. The [bidirectional audit](ice_audit.md) tests the assignment independently of the hand trace and compares the other two uncertain sites as well. Its RMS is 2.274 px with a maximum of 5.135 px. It was developed after the trials. The labels are the archived survey values throughout.

## Current offline evaluation

[Two independent attempts on this instruction](pilot/README.md) include raw responses, scores, diagnostics and a replay script.
