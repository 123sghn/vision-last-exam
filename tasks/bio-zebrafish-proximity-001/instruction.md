# Which fish really passed close to one another?

Watch `/workspace/input.mp4`. Both panels show the same tank at the same time, from above in the upper panel and from the front in the lower panel. The opening freeze marks the head points of five fish A through E in the overhead view. Follow those identities throughout the slowed footage. Each yellow scale bar represents approximately 4 cm in its own view. In the front view, the water surface is at the top.

Which pairs of fish came **strictly less than 4 cm** apart? Use the three-dimensional straight-line distance between the two head points in each recorded frame. Ignore tails, body outlines and any motion between recorded frames. For each qualifying pair, decide which fish was nearer the surface at that pair's minimum three-dimensional distance over the whole clip. Compare the views at the same instant.

Write `/workspace/answer.json` as a single valid UTF-8 JSON array of at most 4096 bytes. Each element must be a string of exactly two distinct uppercase letters from A through E, with the shallower fish first and the deeper fish second. Include each qualifying pair exactly once, in any array order. Do not include both directions of a pair, times, explanations or any other data.

The score is 1 only for the complete set with every direction correct. Labels are case-sensitive. Missing or extra pairs, duplicates, invalid files and all other answers score 0.
