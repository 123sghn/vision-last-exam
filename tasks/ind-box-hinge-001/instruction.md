# Follow the four walls of a wooden box

Watch `/workspace/input.mp4`. The opening labels A, B, C and D stay with the same four physical wall panels throughout assembly and teardown. The lid, the notched base and the loose wooden block have no labels. Use the camera's point of view for left and right.

Reconstruct the following operations in order.

1. **tape** — Which walls do the two strips of black tape join to the lid? Give the walls in the order the strips are first applied.
2. **wall** — Which one wall do both metal hinges connect to the lid?
3. **install** and **remove** — Name each hinge by the neighboring wall closest to it at that end of the hinged edge. List the two hinges in installation order, then in removal order. Within each phase, order the hinges by the first time the screwdriver engages a screw on each hinge. Count each hinge once per phase.
4. **mallet** — After the hinges come off, the worker uses a mallet to loosen the notched base in two bouts, setting the mallet down in between. For each bout, give the wall facing the camera directly below the base as the blows begin.
5. **corner** — After the base and loose block come out, the worker stands the empty frame on one wall, then tilts it to knock it apart. Look at the opening while the frame is still standing squarely on the table, just before this final tilt. Which walls form its upper-left corner? Give the wall on the left first and the wall across the top second.

Write one UTF-8 JSON object without a byte order mark to `/workspace/answer.json`, at most 4096 bytes. Use exactly the six keys above. Each value must be a string of uppercase wall letters with no separators. Use one letter for `wall` and two for each other key. Do not report times or frame numbers.

The score is 1 only for a case-sensitive exact match on every field, regardless of key order. Everything else scores 0, including a missing file, duplicate or extra keys, wrong types and invalid JSON such as NaN or Infinity.
