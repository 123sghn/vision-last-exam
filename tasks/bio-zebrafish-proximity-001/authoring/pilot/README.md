# Blind trials on the revised task

Each configuration made one attempt in a fresh Codex context. Only [these inputs](inputs.sha256) were supplied, as `instruction.md` and `input.mp4` in a local working directory standing in for `/workspace`. The shell ran under a macOS sandbox with networking denied and other project files excluded. Both sessions could run Python, NumPy, SciPy, OpenCV and FFmpeg and inspect extracted images. Web retrieval was excluded (`web_search = 0`). The solvers had no grader feedback, reference solution, source annotations or previous conversation.

| Configuration and original submission | Reward | Method reported after submission |
|---|---:|---|
| [GPT-6 Astra](first.json) | 1/1 | Tracked heads overhead and checked depth and identity using the front view. Flagged uncertainty near overlaps. |
| [GPT-6.2 Astra](second.json) | 1/1 | Tracked heads in both panels, evaluated all 120 orders and checked the winner under several perspective corrections. |

The task's `tests/test.sh` scored the saved responses after submission. Each row is a single example. Model names identify the selected configurations. The underlying service builds were not independently verified. These were offline Codex sessions with a soft time budget, separate from the Harbor oracle and nop checks. Two runs cannot estimate pass rates or establish a gap between models.

## Previous version

The [previous prompt and evidence](https://github.com/123sghn/vision-last-exam/tree/09e5ee1a81129137e0f3524c30d4b0710c12d6ff/tasks/bio-zebrafish-proximity-001) had one successful video pilot and a separate text-only control. Two more runs on that version also scored 1/1 each ([GPT-6 Astra](previous-first.json), [GPT-6.2 Astra](previous-second.json)). They were scored against the previous verifier and are excluded from the revised results.
