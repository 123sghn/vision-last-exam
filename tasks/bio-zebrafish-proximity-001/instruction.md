# A circuit through the shoal

Which five fish, in which order, form the closest **time-ordered circuit** of sustained encounters?

Watch `/workspace/input.mp4`. The upper panel looks down into the tank. The lower panel shows the same instant from the front. The colored dots on the opening freeze identify the head points of A through E in the overhead view. Both scale bars represent approximately 4 cm. The views share the horizontal tank axis. The front view supplies depth below the surface, which the overhead view cannot show. Allow for perspective.

Ignore the 36 frames of the labeled freeze. Use the remaining 410 frames in order, with no interpolation between frames.

1. Choose a starting fish and visit each of the other four exactly once, then return to the starting fish. This makes five successive pairs.
2. Assign each pair one continuous window of **30 frames**. Windows must follow the pair order without overlap. Gaps are allowed. The last window must finish before the video ends or on the last frame. There is no wraparound in time.
3. For each window, take the **root mean square** of the three-dimensional head-to-head distances in cm for its pair. Square each of the 30 distances, average those squares and take the square root. Use the heads, regardless of where the tails or outlines overlap.
4. Minimize the **sum of the five window values** over both the order and the windows. The starting fish matters because the first window must be the earliest. Only the winning order is requested.

Write one UTF-8 JSON array to `/workspace/answer.json` (at most 4096 bytes, no byte order mark). Use each of the five uppercase single-letter labels once, starting with the first fish. Do not repeat it at the end. Do not include distances, times or other fields.

Only the exact ordered array scores 1. A different starting point, a different order, a missing or repeated letter, invalid JSON, a missing file or any other format scores 0.
