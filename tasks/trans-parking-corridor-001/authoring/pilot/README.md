# Offline self-evaluation on the submitted instruction

Two separate Codex agents received the same instruction and media in different local workspaces. Each could run code and inspect images. The shell was restricted to its own working files and toolchain within the user directory by a macOS sandbox with networking denied. No web retrieval was used (`web_search = 0`). Each agent started without the authoring conversation, published source records, other agent's work, verifier, reference solution or grading feedback. The local workspace root stood in for `/workspace`. The target duration was about 12 minutes per session, without an enforced cutoff. Each agent submitted once.

Model names are the selected configurations (`gpt-6-astra` and `gpt-6.2-astra`), without independent verification of the served build or reasoning setting. These trials are separate from the Harbor oracle and nop checks. They do not estimate population pass rates.

| Submitted output | Reward | Diagnostic |
|---|---:|---|
| [GPT-6 Astra](first.json) | 1 | bottleneck gap 0.000 m, width error 0.101 m |
| [GPT-6.2 Astra](second.json) | 1 | bottleneck gap 0.000 m, width error 0.081 m |

## Methods

**GPT-6 Astra** — Matched the car roster to video frames, reconstructed depths and camera pose, marked the visible body corners and evaluated every car triple. Vehicle heading and partly hidden body boundaries were the largest uncertainties.

**GPT-6.2 Astra** — Matched roster patches back to the drive, fitted rectangles to stereo point clouds and evaluated the eligible triples. Partially obscured body edges affected the placement estimates.

## Reproduction

Run `python authoring/pilot/replay.py` from the task directory. It checks [input hashes](inputs.sha256), both submitted files and their binary scores using the current task verifier. See [the diagnostics](assessments.json) for details. The originals and diagnostics are kept outside the agent workspace.

The [earlier attempts](../history/README.md) concern a previous instruction and are kept separate.
