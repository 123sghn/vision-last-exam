# Blind trials

Each trial started in a new Codex context with only instruction.md and the public assets. Python, OpenCV, NumPy, SciPy and local shell execution were available. The shell sandbox denied network access, and web search was unused. The requested working time was approximately 16 minutes per session, shorter than the full task budget. These are small-sample self-evaluations, not official benchmark results. No grader output was returned during solving.

| Model | Run | RMS in px | Within 18 px | Reward |
| --- | ---: | ---: | ---: | ---: |
| GPT-6 Astra | 1 | 6.38 | 14/14 | 1 |
| GPT-6.2 Astra | 1 | 6.11 | 14/14 | 1 |
| GPT-6 Astra | 2 | 6.37 | 14/14 | 1 |
| GPT-6.2 Astra | 2 | 5.41 | 14/14 | 1 |

- [a.json](a.json) · GPT-6 Astra, run 1. Estimated relative offsets of 0.21 and 2.45 frames and fitted individual flight planes with contact continuity. Alternative constrained models disagreed by 20–35 px in horizontal position near C frames 150 and 158.

- [b.json](b.json) · GPT-6.2 Astra, run 1. Used court markings and net posts, then estimated depth from the adjoining stereo intervals. Fitted gravity and drag to B across contacts at 139.87 and 162.55, with an earlier 1.44 px RMS check on visible C.

- [c.json](c.json) · GPT-6 Astra, run 2. Jointly fitted the cameras, net landmarks and individual flights to the available stereo observations. Scored 2.28 px RMS on held-out visible C. Alternative predictions differed by up to 2.32 pixels.

- [d.json](d.json) · GPT-6.2 Astra, run 2. Used 519 court-line measurements, background subtraction and a joint 3D flight model. Withholding 40 visible frames from A and C gave 5.7 px RMS in C. Near C frames 150–166 a half-frame shift can change the projection by about 12 px.

Replay an answer from the task directory with `python tests/evaluate.py authoring/pilot/a.json tests/gt.json /tmp/reward.txt /tmp/report.json`, substituting the desired file name.
