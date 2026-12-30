# Reconstructing an interrupted trajectory

[Alencar and de Freitas, UVY](https://doi.org/10.5281/zenodo.21303900) describe Creative Commons Attribution footage and automatic proposals reviewed and corrected in CVAT. The archive lists no original video title or channel URL for this clip. NOTICE identifies the deposit and license. The subjects are distant participants at a public sporting event. No identity, voice or personal information is requested.

## What was withheld

Two chronological excerpts from the same real recording retain all 402 frames. The scoreboard region is suppressed. In each flight the first and last four central observations are retained, a 0.10 s span per burst at 30 fps. The same horizontal region is blanked in the remaining flight frames before intra-only encoding. No pixels are blended, swapped, synthesized or added to the surviving material. Every camera cue in a margin comes from that very frame. Each archived target box lies wholly in the withheld band. One pooled error is computed on the entire track, without any frame or flight veto.

Run `python authoring/verify_source.py /path/to/volley_V03` using Python 3.11+, NumPy, OpenCV and SciPy 1.13+ to reproduce [the measurements](diagnostics.json). It checks the original video, track and shared movie hashes. Add `--video` with FFmpeg and x264 in a clean directory to recreate rebuilt.mp4. The optional `--evidence DIRECTORY` exports the two witness sheets. Encoder versions can change byte hashes.

## Evidence and limitations

The [visible observations](measured.jpg) cover 52 centers from the two bursts around each gap. Source labels helped locate 49 witness crops with positions rounded to a 32 px grid. Three additional measurements came from frames 75–77. Frames 82, 83, 162 and 292 have no click. The reference has access to these hand measurements. The solver workspace has only the redacted video. The [revealed centers](reveal.jpg) use the unmasked source. The published human-reviewed boxes are an operational reference for blur and occlusion. They are not instrumented positions.

Track features between frames in the surviving bands. Fit a similarity transform by consensus. Undo the camera motion, fit quadratic paths sharing a median vertical acceleration across flights, then transform back. The native reference has pooled RMS error 12.15 pixels, versus 40.06 without camera motion. The 15 px allowance is on the scale of a blurred ball. The 32 px counts in diagnostics.json are descriptive only. Direct interpolation, with no image motion, reaches best RMS 31.76 px with the manual observations and 25.41 px even with all 56 visible archive centers. Each set uses 63 related settings on the same data. Neither is a blind sample of model performance.

If independent uniform point guesses achieved 15 px pooled RMS, at least half the errors would be within 22 px. Even the expected fraction within that radius is at most π × 22² / (1280 × 720). By Markov's inequality the chance is below 0.34%. Physical trajectories have strong prior structure.

The original uploader and title remain absent from the deposit. Resolve the underlying attribution and review the people visible in the sports footage before publication.

## Current offline evaluation

[Two independent attempts on this instruction](pilot/README.md) include raw responses, scores, diagnostics and a replay script.
