"""Run with the folder containing the extracted UD-sample2.zip BMP files and headers."""

import sys, json
from pathlib import Path
import numpy as np
import cv2 as cv

p = Path(sys.argv[1])
a = Path(__file__).resolve().parent
t = a.parent
draw = json.loads((a / "selection.json").read_text())
data = {}
im = {}
for v, (j, k) in zip(
    draw["order"], [(j, k) for j in range(23, 32) for k in range(23, 32)]
):
    key = f"Snap_{j}_{k}"
    h = dict(
        s.split("=", 1)
        for s in (p / (key + "-bmp.hdr")).read_text("latin1").splitlines()
        if "=" in s
    )
    data[v] = np.array([-float(h["StageX"]), float(h["StageY"])]) * 1e6
    x = cv.imread(str(p / (key + ".bmp")), 0)
    im[j, k] = x
    if v == 0:
        continue
    y = cv.imread(str(t / "environment/assets" / f"field{v:02}.png"), 0)
    assert np.array_equal(
        cv.resize(x[144:-144, 144:-144], (368, 368), interpolation=cv.INTER_AREA), y
    )
    im[j, k] = x
site = 1 + np.rint((data[0] - np.min(list(data.values()), axis=0)) / 90).astype(int)
print("site from stage headers", site)
assert json.loads((t / "tests/gt.json").read_text()) == dict(site=site.tolist())
# Validate the sign and step on the independent overlap regions removed from the fields.
for axis in [0, 1]:
    steps = []
    for (j, k), x in im.items():
        other = j + 1 - axis, k + axis
        if other not in im:
            continue
        u, v = (x, im[other]) if not axis else (x.T, im[other].T)
        m = cv.matchTemplate(u[:, -205:], v[48:-48, 5:75], cv.TM_CCOEFF_NORMED)
        _, s, _, (a, b) = cv.minMaxLoc(m)
        steps.append([s, a + 814, b - 48])
    print(
        "Axis",
        axis,
        "min/median/max of correlation, forward pixels, transverse pixels",
        np.percentile(steps, [0, 50, 100], axis=0),
    )
    assert min(i[0] for i in steps) > 0.8
