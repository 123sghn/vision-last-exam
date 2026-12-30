# Which pins catch the string again?

In `/workspace/input.mp4`, ants carry a ring across a field of blocks. Imagine a string anchored at the white START dot. Its free end follows the **center of the ring**. A reel at START continuously takes up slack. As the ring doubles back, a pin can stop bending the string and catch it again.

Use the centers of the 24 letter badges A through X as fixed point pins. Ignore the blocks and the size of the badges. The string can slide and cross itself. It cannot pass through a pin or lift off the board.

Use the 640 video frames in playback order, with the START and END dots as the first and last center positions. Connect successive positions by straight segments. At each frame, tighten the path traced so far to the shortest shape reachable without crossing a pin. A pin is in contact only if the taut string **changes direction** there.

Which of the pins bending the string at END also went through the following sequence?

- The pin was in contact for at least five consecutive frames.
- It then stayed out of contact for at least five consecutive frames. At least one other pin must remain in contact throughout that entire gap.
- It then came back into contact for at least five consecutive frames.

These must be three adjacent runs for that pin, with no intervening flicker. Count a pin at most once. List qualifying pins in the order they occur along the **final** taut string from START to END. No times or frame indices are needed.

Write a single UTF-8 JSON array of uppercase single-letter strings to `/workspace/answer.json` (at most 4096 bytes, no byte order mark). Use an empty array if no pins qualify. Only the exact ordered array scores 1. Missing or extra entries, duplicates, invalid JSON, other types and all other answers score 0.
