# Read the silent narrator

One English speaker read six passages in an MRI scanner. The audio is gone and the excerpts are out of order. Match each of the 24 numbered excerpts in `/workspace/input.mp4` to the phrase spoken in it.

Each card below is a stretch of the original script. Each occurs in exactly one excerpt. An excerpt can include other words, partial words or pauses on either side. The cards are in no particular order. Use each once.

| Card | Phrase |
| --- | --- |
| A | some juice followed by a coke |
| B | the one who first succeeded |
| C | the more he blew the more |
| D | the north wind blew as hard |
| E | the north wind gave up |
| F | an old black frock coat |
| G | banana oil grandfather likes |
| H | ripped pants look like a cheap version |
| I | a boiling pot of gold |
| J | beard clings to his chin |
| K | upon a small organ |
| L | as a prism and form a rainbow |
| M | your good pants look great |
| N | wrapped in a warm cloak |
| O | short walk in the open air |
| P | several buttons missing |
| Q | she had your dark suit |
| R | people look but no one ever finds |
| S | the north wind and the sun |
| T | twice each day he plays |
| U | take his cloak off |
| V | all about my grandfather |
| W | into many beautiful colors |
| X | the north wind was obliged |

The view is a slice through the middle of the head, with the lips to the left. Air looks dark. Each excerpt contains 225 consecutive frames from the scanner, shown in order at a slower rate of 50 frames per second. Excerpt 01 begins at frame 0.

Look for sequences of gestures. The lips usually meet for p, b and m, and protrude for w or the vowel in blew. The soft palate can lower for nasal sounds. The back of the tongue rises toward the soft palate for the k in coat. Gestures can overlap or weaken in connected speech. Several cards share words, so check what the speaker does before and after the repeated sounds.

Write `/workspace/answer.json` as a single UTF-8 JSON object of at most 4096 bytes with the sole key `"phrases"`. Its value must be an array of 24 one-letter strings, the card letters A through X in excerpt order 01 through 24. Letters are uppercase and must occur exactly once each. No duplicate keys, extra fields, nonstandard numbers, byte order mark or extra text. An exact match scores 1. Every other submission scores 0.
