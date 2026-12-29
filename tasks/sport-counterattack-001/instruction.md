# Whose run led to the shot?

A soccer tracking export lost the link between its two axes. Each of 20 outfield players has a lettered X trace and a numbered Y trace. Restore the pairs and reconstruct the play from the silent video at `/workspace/input.mp4`.

The X sheet comes first, then the Y sheet, then one uninterrupted panoramic view. Each sheet lasts 75 frames. The game runs from frame 150 through 654, counting from zero at 25 fps. Blue are attacking to the right. Goalkeepers and officials have no traces. The dark patch near the bottom covers a removed graphic and can hide parts of a run.

## Reading the sheets

- Each chart shows one player's signed displacement in metres from their own location in the first game frame. Starting positions are unknown. Positive values are above zero on both charts.
- X increases toward the right goal. Y increases toward the near touchline, at the bottom of the picture. The field is 105 m long and 68 m wide. Use ground positions and allow for the curved projection. Pixel distances do not scale uniformly into metres.
- There are 21 dots per chart, from 0 through 20 seconds at one-second intervals. Dot 0 corresponds to frame 150 and dot 20 to frame 650. Connecting lines are guides. The field measurements are approximate and quantized.
- A through J and 01 through 10 are blue. K through T and 11 through 20 are white. The two lists were shuffled separately within each team.

## Reconstructing the play

Use X letters for the players. Report the blue thrower, the blue player who sends the ball upfield, the white player who redirects that ball, the six successive blue passers after the turnover, and the blue shooter, in that order. Count a first-time pass. Do not count a receiving touch or a dribble as a separate pass. Repeat a letter whenever the same player acts again.

## Answer

Write `/workspace/answer.json` as one UTF-8 JSON object of at most 4096 bytes with exactly two keys.

- `channels` is an object mapping each uppercase letter A through T to its partner, a two-character string from 01 through 20. Use each letter and number exactly once.
- `play` is an ordered array of ten uppercase single-letter strings from A through T as specified above.

Object key order is irrelevant. No duplicate keys, extra fields, extra text, byte order mark, NaN or Infinity. An exact match on both parts scores 1. All other submissions score 0.
