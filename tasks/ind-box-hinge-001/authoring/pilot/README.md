# Local pilot on the packaged input

2026-12-29. GPT-6 via Codex. One fresh solving context with the final English instruction and video. The local command environment disabled network access, excluded the rest of this project and supplied a writable working directory in place of /workspace. The solver could run Python, NumPy, OpenCV and FFmpeg and inspect extracted frames. It had no reference files or grading feedback.

[Recorded answer](final_input.json) · [Input hashes](inputs.sha256) · **Reward 1**

The pilot followed tabs and joints across the turns and rechecked the independent movement of the loose lid. Both teardown fields and all four assembly fields match the two-camera reconstruction.

The solver tracked the wall tabs and corner joints through the flips and turns. It rechecked the loose lid motion and got all six fields correct. Skipping the turn between mallet bouts preserves the original four assembly fields but changes both teardown answers.

One separate text-only session received the four proposed prompts without media. Its [guess for this prompt](prompt_only.json) received 0. There are no auxiliary JSON, text or coordinate files alongside the video, so the no-media metadata condition uses exactly the same information. Its score is the same observation, not a second independent run.

The files are final responses and reproducibility notes. No private model reasoning is included. Scores were obtained by passing the saved responses to the local task verifier. These are single local probes. They give no estimate of pass rates or trained-human difficulty.
