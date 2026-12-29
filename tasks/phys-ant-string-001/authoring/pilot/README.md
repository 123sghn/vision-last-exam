# Local pilot on the packaged input

2026-12-29. GPT-6 via Codex. One fresh solving context with the final English instruction and video. The local command environment disabled network access, excluded the rest of this project and supplied a writable working directory in place of /workspace. The solver could run Python, NumPy, OpenCV and FFmpeg and inspect extracted frames. It had no reference files or grading feedback.

[Recorded answer](final_input.json) · [Input hashes](inputs.sha256) · **Reward 1**

The pilot estimated the moving center from video pixels, canceled backward crossings and recomputed the constrained shortest route under every removal. Its result matched the source-derived route and all secondary releases.

The attempt tracked all 640 frames and solved both parts by canceling backtracking and recomputing the path after each removal. A one-frame-per-second control reproduced the full answer in only 2/30 offsets on the source track and 0/30 on the independently extracted track. A last-crossing simplification also works here when followed by a geometric solve.

One separate text-only session received the four proposed prompts without media. Its [guess for this prompt](prompt_only.json) received 0. There are no auxiliary JSON, text or coordinate files alongside the video, so the no-media metadata condition uses exactly the same information. Its score is the same observation, not a second independent run.

The files are final responses and reproducibility notes. No private model reasoning is included. Scores were obtained by passing the saved responses to the local task verifier. These are single local probes. They give no estimate of pass rates or trained-human difficulty.
