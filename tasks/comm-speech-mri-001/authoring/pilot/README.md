# Independent trials on the final input

Two fresh Codex sessions, one completed attempt per model, on 2026-12-29.
Each was given just the [same instruction and silent video](inputs.sha256),
with no advance knowledge of the task. Python, FFmpeg, local frame
inspection and up to 15 minutes per attempt were available. No grading
feedback, hints or retries. No web search (`web_search = 0`). The
solver shell ran under a macOS sandbox that denied network access
and reads of other project files. A local directory stood in for
/workspace. Neither session saw authoring files or the worked solution.

| Model and raw answer | Correct | Reward |
| --- | --- | ---: |
| [GPT-6 via Codex (session default)](video-1.json) | 24/24 phrases | 1 |
| [GPT-6.2 Astra via Codex](video-2.json) | 24/24 phrases | 1 |

## Attempt 1

The reader aligned the MRI views and tracked the lips, tongue and
soft palate. Repeated words provided comparisons across excerpts.
The reader reported the greatest uncertainty in 07 (K), 14 (O) and
23 (P). The timing matched, but several gestures were weak.

All phrases were recovered.

## Attempt 2

The reader located the shared “north wind” and “pants look” sequences
and aligned likely sounds to visible lip and tongue constrictions. A
second analysis within this session used speech patterns estimated
from the other excerpts to check the assignment. The reader was least
certain about 07 (K) and 23 (P), citing weak closures.

All phrases were recovered.


## Interpretation

[Machine-readable results](results.json) show submitted and expected
values in that order for each error, using one-based positions. The
reported rewards use the packaged verifier on the original answer
files. No partial credit was awarded. These are two individual runs.
They cannot establish population accuracy, a model ranking or the
outcome of an independent review.

Both full attempts succeeded. Saturation remains a real possibility.

The separate first reading used by the reference calculation was
unavailable to both readers. Neither the calibration result nor the
guided searches for repeated phrases are additional blind trials.
See the [visual checks for all 24 excerpts](../README.md) and the
[original recording audit](../source/SOURCE.md).

Before a correction to two cards, one offline GPT-6 session and one
offline GPT-6.2 Astra session with code each got 24/24 on the same
movie. Both identified “grandfather” following the pause in 19. The
first reader explicitly questioned “answers”. These observations
prompted the [second-reading audit](../source/SOURCE.md). We report
only fresh sessions in the table above.

Two sessions on the corrected prompt were interrupted before writing
answers. They have no score. The table uses two fresh sessions with
no access to the interrupted work.
