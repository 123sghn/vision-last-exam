# Local pilot on the packaged input

2026-12-29. GPT-6 via Codex. One fresh solving context with the final English instruction and video. The local command environment disabled network access, excluded the rest of this project and supplied a writable working directory in place of /workspace. The solver could run Python, NumPy, OpenCV and FFmpeg and inspect extracted frames. It had no reference files or grading feedback.

[Recorded answer](final_input.json) · [Input hashes](inputs.sha256) · **Reward 1**

The pilot followed the labeled heads in synchronized views and inspected the closest passes. Its pair list and depth directions agree with the independent XYZ reconstruction. The solver reported uncertainty from camera perspective.

The solver followed both views and checked close passes at full resolution. It recovered all pairs and directions despite projection error. Intersecting the two clip-wide proximity lists still includes a spurious pair. A simpler simultaneous max-projection test can also succeed given labeled heads, so difficulty mainly concerns cross-view identity and depth reasoning.

One separate text-only session received the four proposed prompts without media. Its [guess for this prompt](prompt_only.json) received 0. There are no auxiliary JSON, text or coordinate files alongside the video, so the no-media metadata condition uses exactly the same information. Its score is the same observation, not a second independent run.

The files are final responses and reproducibility notes. No private model reasoning is included. Scores were obtained by passing the saved responses to the local task verifier. These are single local probes. They give no estimate of pass rates or trained-human difficulty.
