# Independent trials on the final input

Two fresh Codex sessions, one attempt per model, on 2026-12-29.
Each was given just the [same instruction and silent video](inputs.sha256),
with no advance knowledge of the task. Python, FFmpeg, local frame
inspection and up to 15 minutes per attempt were available. No grading
feedback, hints or retries. No web search (`web_search = 0`). The
solver shell ran under a macOS sandbox that denied network access
and reads of other project files. A local directory stood in for
/workspace. Neither session saw authoring files or the worked solution.

| Model and raw answer | Correct | Reward |
| --- | --- | ---: |
| [GPT-6 via Codex (session default)](video-1.json) | 20/20 pairs and 10/10 actions | 1 |
| [GPT-6.2 Astra via Codex](video-2.json) | 20/20 pairs and 10/10 actions | 1 |

## Attempt 1

The reader estimated the curved projection from pitch markings and
compared the charts with observed ground positions. Checks between
the chart times supported all pairs. The lower mask was an obstacle
for J. The visible parts of the run supported pairing J with 02.

Both parts were recovered in full.

## Attempt 2

The reader used field markings and player positions at one-second
intervals. Frame-by-frame inspection supported the first-time pass by
F. The least certain action was E's pass toward A, with the ball briefly
obscured by C and a defender.

Both parts were recovered in full.


## Interpretation

[Machine-readable results](results.json) show submitted and expected
values in that order for each error, using one-based positions. The
reported rewards use the packaged verifier on the original answer
files. No partial credit was awarded. These are two individual runs.
They cannot establish population accuracy, a model ranking or the
outcome of an independent review.

Both full attempts succeeded. Saturation remains a real possibility.

A two-view baseline given matched player identities and the fitted
camera scored at most 13/20 pairs. Neither chart has starting locations
or the ball. At the aerial interception and midfield deflection,
possession must be checked using relative depth and ball direction.
The controls in the [design notes](../README.md) are separate from these
two full-input trials.
