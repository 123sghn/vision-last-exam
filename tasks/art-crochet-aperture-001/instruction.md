# How wide is the opening in the crochet?

A flat view of a loop can underestimate how much room it has. Near and far strands lie at different depths. Find the direction and position of a straight passage with the most clearance through the **largest enclosed opening**.

## Survey

The files `/workspace/z000.png` through `/workspace/z098.png` are consecutive grayscale cross-sections of the same micro-CT scan. Each covers 297 × 462 sample centers. Pixel coordinates start at (0,0) in the top left, x right and y down. The number in the filename is z. Spacing is one unit on every axis. Treat every sample center with gray value at least 32 as a material point. Use these points directly, without a surface interpolation or a voxel radius.

To identify the opening, look straight along z. A column is open if it contains no material point at any depth. Group open columns using horizontal and vertical neighbors only. Discard groups that touch an image edge. Take the group with the most columns.

## Measurement

The passage is a straight segment through the scan. Specify it with four integers `[x,y,u,v]`.

- Its midpoint is (x,y,49). The column (x,y) must belong to the opening defined above.
- Its endpoints are (x−u,y−v,0) and (x+u,y+v,98). Both must be in the scan, including the edges. Thus every endpoint has x between 0 and 296 and y between 0 and 461.
- The tilt from the scan axis is at most 45 degrees, so u² + v² ≤ 49².

Its clearance is the **minimum Euclidean distance from any material point to the continuous segment**, rounded down to a whole number of sample spacings. A distance exactly equal to an integer counts at that integer. Find a segment maximizing this whole-number clearance. Only the midpoint has to project inside the opening.

## Answer

Write one UTF-8 JSON object to `/workspace/answer.json` with just the key `axis` and the four integers above as its value. Any maximizing segment scores 1. All other answers score 0, including invalid JSON, missing, extra or duplicate keys, booleans, non-integers, wrong lengths or files over 1,048,576 bytes.
