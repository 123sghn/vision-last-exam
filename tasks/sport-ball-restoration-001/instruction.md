# Reconstruct the missing ball path

The camera follows a volleyball rally, sometimes panning faster than the ball. A horizontal band of the picture is missing in seven stretches of flight. Restore the ball's path **as it would appear in the moving picture**, including the camera motion.

The silent `/workspace/input.mp4` has two excerpts, frames 0–213 and 214–401. Decode in display order at 30 frames per second. All frame numbers are zero-based and both ends of each interval are included. Within each listed flight, the match ball travels freely between contacts. Only the first and last four central-band frames of each flight survive. The missing region covers rows 93 through 509 during the gap. The top 60 rows are blank throughout.

The unmasked margins come from the same original frame. Only the match ball counts. Follow the camera through each gap using what remains visible.

| Flight | Whole flight window | Missing frames | Points to return |
|---|---|---|---|
| A | 8–53 | 12–49 | 38 |
| B | 57–78 | 61–74 | 14 |
| C | 81–125 | 85–121 | 37 |
| D | 162–204 | 166–200 | 35 |
| E | 228–274 | 232–270 | 39 |
| F | 278–295 | 282–291 | 10 |
| G | 315–344 | 319–340 | 22 |

Each point is the image center of the ball, including the center of any motion blur. Use `[x,y]` in original pixels with the top left pixel center at (0,0), x right, y down. The allowed ranges are 0 through 1279 for x and 0 through 719 for y, inclusive.

Write `/workspace/answer.json` as a UTF-8 object with exactly the seven uppercase flight keys. Each value is a list of points, one per missing frame in increasing frame order. Use finite JSON numbers. File limit 1,048,576 bytes. Missing or extra entries, duplicate keys, invalid JSON, wrong lengths or types score 0.

The reference uses the centers of the archived ball boxes in the complete footage. Score 1 when the square root of the mean of all **195 squared Euclidean errors** is at most **15 pixels**, inclusive. There is no separate per-frame or per-flight cutoff. All other answers score 0.
