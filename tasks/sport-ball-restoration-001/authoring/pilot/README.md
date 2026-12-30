# Offline self-evaluation on the submitted instruction

Two separate Codex agents received the same instruction and media in different local workspaces. Each could run code and inspect images. The shell was restricted to its own working files and toolchain within the user directory by a macOS sandbox with networking denied. No web retrieval was used (`web_search = 0`). Each agent started without the authoring conversation, published source records, other agent's work, verifier, reference solution or grading feedback. The local workspace root stood in for `/workspace`. The target duration was about 12 minutes per session, without an enforced cutoff. Each agent submitted once.

Model names are the selected configurations (`gpt-6-astra` and `gpt-6.2-astra`), without independent verification of the served build or reasoning setting. These trials are separate from the Harbor oracle and nop checks. They do not estimate population pass rates.

| Submitted output | Reward | Diagnostic |
|---|---:|---|
| [GPT-6 Astra](first.json) | 1 | 195/195 centers returned, pooled RMS 9.56 px |
| [GPT-6.2 Astra](second.json) | 1 | 195/195 centers returned, pooled RMS 8.93 px |

## Methods

**GPT-6 Astra** — Measured the visible ball centers, estimated camera motion from the unmasked margins and fitted cubic curves in stabilized coordinates. The agent flagged perspective changes during strong pans and blur near the endpoints.

**GPT-6.2 Astra** — Tracked the visible ball and estimated camera motion in the surviving margins. Fitted separate trajectories in stabilized coordinates. The agent identified release speed in flight E as its largest uncertainty.

## Reproduction

Run `python authoring/pilot/replay.py` from the task directory. It checks [input hashes](inputs.sha256), both submitted files and their binary scores using the current task verifier. See [the diagnostics](assessments.json) for details. The originals and diagnostics are kept outside the agent workspace.
