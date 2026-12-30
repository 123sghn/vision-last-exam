# Which three cars should move?

You have three parking permits for an off-site lot. Move exactly three cars to that lot, then lay out a straight passage between the remaining cars in each of 11 sections. **Make the narrowest section as wide as possible.** The same three cars disappear everywhere they occur. Each section can have its own pair of straight, parallel boundaries. Report the three car IDs and the resulting bottleneck width.

This is an offline geometry puzzle. Consider only the specified parked vehicles. Ignore curbs, regulations, other traffic, how the cars leave and how different passages connect.

## From the drive to the roster

- `/workspace/street.mp4` is a silent video. Count frames from zero in display order. Frames 0 through 94 show one continuous drive. Each frame stacks two synchronized 1242 by 374 pixel views, left above right. The cameras move and turn. There is local privacy filtering on signage, a pedestrian and the lower part of the images.
- Frames 95 through 99 repeat **one contact sheet**. In reading order (left to right across each row, top row first), the 7 columns by 5 rows are cars P01 through P35. Each tile is a 176 by 144 crop of one **left** view, before video compression, with a yellow ring at local pixel (88,72) marking part of the car. The first tile starts at (5,14). There are no gaps. Tiles have no change in scale or orientation. The marked pixel identifies a car and can lie far from its center. Follow the car in the drive to obtain a better view when needed.
- `/workspace/survey.json` gives each surveyed body's length and width in metres, plus a reference frame and two lists of car IDs for each section A through K. These assignments take precedence over apparent screen position. List order is irrelevant. The 35 listed cars are stationary throughout the drive.

## Geometry

In each section use the rectified survey coordinate system **at its own reference frame**. X increases rightward, Y downward and Z forward, in metres. The common origin is near, but not exactly at, the upper camera. For either view the pixel coordinates of a 3D point are

```text
u = (721.5377 X + 609.5593 Z + tx) / (Z + tz)
v = (721.5377 Y + 172.8540 Z + ty) / (Z + tz) - 1

               tx          ty          tz
left        44.85728    0.2163791   0.002745884
right     -339.52420    2.1999360   0.002729905
```

Here (0,0) is the top-left pixel center of each view separately. The subtraction accounts for a one-row crop. Use the XZ plan view. Model each listed car as a solid, oriented rectangle enclosing its main body, excluding mirrors. The hidden reference uses independent laser-survey boxes. Their dimensions are in the roster. Each corner coordinate in the XZ plane is rounded once to the nearest millimetre.

## Placement and objective

The width calculation uses three variables per section.

1. `a` in metres, the centerline's X at Z = 12 m.
2. `b`, a dimensionless slope in the inclusive interval [-0.65, 0.65].
3. `w` in metres, the positive separation **along X at fixed Z**, not perpendicular to the lines.

Write `c(Z) = a + b (Z - 12)`. The left and right boundaries are `c(Z) - w/2` and `c(Z) + w/2`. All lines extend indefinitely.

For a given set of three cars, delete those IDs from every section. The set is **eligible** only if every section still has at least one car in each group. For each section let W be the maximum w over the allowed slopes and offsets for which all remaining corners in that section satisfy

- Left group: `X <= c(Z) - w/2`.
- Right group: `X >= c(Z) + w/2`.

The set's bottleneck M is the **minimum of the eleven W values**. Let `M*` be the largest M among all eligible sets. These optima use exact surveyed corners with no allowance. You need only report the bottleneck of your chosen set.

## Score and output

Write one UTF-8 JSON object to `/workspace/answer.json`, at most 8192 bytes. Use exactly two keys.

- `move` is an array of three distinct car IDs as strings from P01 through P35, in any order.
- `width` is a single positive finite JSON number in metres, between 1e-12 and 100 inclusive. Estimate M for your chosen set.

Score 1 for any eligible set with M at least M* minus 0.55 m and reported width within 0.55 m of its M. Both limits are inclusive and use exact decimal values. All other answers score 0, including duplicate or extra keys, missing entries, invalid JSON, booleans and wrong types.
