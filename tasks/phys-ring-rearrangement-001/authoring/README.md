# Detecting a local rearrangement

[Poincloux and Takeuchi](https://doi.org/10.5281/zenodo.10961344) provide photographs and measured centers from the first cycle at γ = 0.40 and Φ = 1.00. Use `python authoring/verify_source.py /path/to/manuscript_data` with NumPy and OpenCV. Add `--video` in an empty directory with FFmpeg and x264 to reproduce the crop. Input hashes, frame numbers, cycle and camera clocks are checked. Only the photographs appear in the workspace. No marks, gauges, readings or modeled particles have been added.

The experimental center table gives 316 persistent tracks over 16 observations. They are a separate analysis of the same photographs, independent of our tracker. A common translation of (−92,19) pixels aligns them with the video. Translation cancels in the vectors. The rectangular interior leaves a margin for neighborhoods of about one ring spacing plus the moving boundaries. Six nearest neighbors give a first-shell estimate in a dense planar packing. This convention fixes the analysis even if a ring changes its actual contacts. The search was developed with the published measurements available.

## Independent calculation and resolution

The offline check fits one matrix at a time by least squares. Among 178 interior centers the largest and second-largest root mean square residuals over 96 vectors are 20.326 and 16.318 pixels. The winning center is (1571.73,671.78). Its sixth and seventh nearest centers are 127.87 and 157.53 pixels away. Its nearest other ring is 86.04 pixels away. A 24 px disk is smaller than a third of this spacing and covers uncertainty from contour extraction, crop registration and the choice of where to mark a hole. The acceptance region identifies a single ring. Even a guess restricted to the measured interior centers has probability 1/178.

## What the images resolve

The reference estimates horizontal drift in bands, matches holes between successive exposures and fits all local matrices with a batched pseudoinverse. Run `python authoring/controls.py` for [the sensitivity checks](controls.json). At threshold 21 the position error is 1.38 px. Without drift compensation the result misses by 465 px. Absolute travel also selects a different ring. At thresholds 18, 21, 25 and 30 the selected center stays within 1.6 px. At 13 it changes. On these photographs, after tracking correctly, a simpler score using relative displacements without fitting the matrix also finds the winner. This shortcut limits evidence for mathematical difficulty. The main observable bottleneck is correspondence in a moving collection of nearly identical rings.

## Current offline evaluation

[Two independent attempts on this instruction](pilot/README.md) include raw responses, scores, diagnostics and a replay script.

The follow-up optical-flow check used only the first-frame contour detector from the reference and replaced the subsequent tracking and scoring. Run `python authoring/shortcut.py . /tmp/flow-sweep.json` at the task root. After an initial 5/15 pilot, 39/105 related settings, including those in the pilot, selected the winning ring without fitting local deformation matrices. This is a shortcut risk on this recording.
