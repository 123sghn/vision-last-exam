# When a handhold becomes a foothold

Two climbers take different paths up the same wall in `/workspace/input.mp4`. The opening still maps 15 holds, A through O, in both panels. Each ring identifies the hold at its center. The diagonal row of connected green bulges at O is one hold. The map disappears when the action begins.

Analyze each panel independently. The clips cover different portions of the ascent at different constant speeds. Count only what happens in the moving footage. A grip or foot placement already in use at the start counts as beginning at the first frame of action. Use the climber's own left and right. The views are from behind and are not mirrored.

For **every** marked hold record two strings, in this order.

1. Which hand first gripped it? Use `L`, `R`, or `-` if neither did.
2. Which feet used it, in order of their first placements? Use `L` or `R` for just one foot, `LR` or `RL` for both, and `-` for neither. Count each foot once even if it comes back. The first foot may still be there when the second arrives.

Count a deliberate grasp or a shoe planted on the hold. Look for a hand or toe settling against the hold while the body moves. Ignore brushes, passing limbs, placements on the bare wall and mere occlusion. A contact can continue behind the climber.

Also list the **transfers** in each panel. Include a hold exactly once if the first hand grip began before the first foot placement on that hold. Sort these holds by the elapsed interval from the start of that first grip to the start of that first placement, shortest first. Keep the original start even if a hand releases or another hand takes over. There are no ties. Report only labels for the ranking.

Write `/workspace/answer.json` as one UTF-8 JSON object of at most 4096 bytes with exactly the keys `left` and `right` for the two panels. Each value must be an object with exactly these keys.

- `contacts` is an object with all 15 uppercase hold labels as keys. Each value is a two-string array in the order `["<first hand>", "<feet>"]`.
- `transfers` is the ordered array of uppercase single-letter labels.

Object key order is irrelevant. All strings are case-sensitive and all array orders matter. No extra, missing or duplicate keys, nonstandard numbers such as NaN or Infinity, or additional text. The score is 1 for an exact match across both panels and 0 otherwise.
