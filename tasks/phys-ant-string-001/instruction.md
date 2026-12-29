# Which pins still bend the string?

Watch /workspace/input.mp4. Imagine the ants are paying out a thin string behind them as they carry the ring. The string starts at the white START dot, follows the entire path of the **center of the ring**, including any backtracking, and ends at the cyan END dot.

Imagine a clear board over the video. Each circular letter label A through X marks one pin at its exact center. Only those 24 pins matter. The wooden blocks are below the board.

Hold both ends in place and take up all the slack. The string may slide freely and cross itself, but it cannot pass through a pin or be lifted over one. Use the shortest shape reachable by continuously tightening the actual path on the board. Treat pins and string as having negligible thickness. A pin counts only where it changes the direction of the tight string.

1. Moving along the tight string from START to END, which pins make it turn? Give the letters in order.
2. Try removing each of these pins, one at a time. Always begin again with the original route and all other pins in place. Which removals cause any *other* original bends to disappear when you tighten the string again? For each such removal, give all the other pins that stop making the string turn.

Write /workspace/answer.json as a single UTF-8 JSON object with exactly two fields.

- "bends" is an array of uppercase single-letter strings in route order.
- "release" is an object. Each key is the uppercase letter of a removed pin that frees at least one other pin. Its value is an array of those other uppercase letters, in the original bend order. Exclude the removed pin itself. Omit removals that free no other pin. Use an empty object if none qualify.

Object key order does not matter. Array order matters. The file must be at most 4096 bytes. No duplicate keys, extra fields or commentary. The reward is 1 only for an exact answer to both parts, otherwise 0.
