# Where does the bed rearrange?

As the bed shears, even a rigidly organized patch can shift a long way. Find the **one interior ring** whose original neighbors depart most from a common local deformation over the whole cycle.

The silent `/workspace/input.mp4` shows 16 successive laboratory photographs held for 12 frames each. Use frames 0, 12, …, 180 in display order starting at zero. A center is the area centroid of the hole in a ring. Work in 4000 × 1000 image pixels with the upper-left pixel center at (0,0), x right and y down.

## Define a neighborhood once

Consider every ring whose center in the first photograph satisfies 400 ≤ x ≤ 3600 and 250 ≤ y ≤ 750. This keeps the measured patches away from the boundaries. For each such ring take the six other rings with the closest centers in that first photograph, using Euclidean distance. Neighbors can lie outside the interior. Follow these same identities throughout.

## Measure local rearrangement

For each candidate and photograph form six vectors from its current center to the current centers of its original neighbors. For that photograph, fit one unrestricted real 2 × 2 matrix that maps the six initial vectors onto the corresponding current vectors as closely as possible in least squares. Each candidate and photograph gets its own matrix. Use no extra translation.

Sum the squares of the Euclidean residuals over all six neighbors and all 16 photographs. The ring with the largest sum wins.

## Answer

Write a UTF-8 JSON object at `/workspace/answer.json` with just one key, `center`. Its value is a pair `[x,y]` of finite JSON numbers giving the winning ring's center **in the first photograph**. The published experimental tracks define the reference. A Euclidean error at most 24 pixels scores 1. All other answers score 0, including invalid JSON, missing, duplicate or extra keys, wrong lengths or types and files over 1,048,576 bytes.
