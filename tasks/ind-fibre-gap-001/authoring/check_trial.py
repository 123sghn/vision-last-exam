"""Re-score the first failed trial layout and examine margins withheld from the inputs.
Use the same original scan directory as for recompute.py.
"""

import numpy as np
import cv2 as cv
from pathlib import Path
import sys, json
from functools import lru_cache

folder = Path(sys.argv[1])
a = Path("authoring")
row = json.loads((a / "trial_A.json").read_text())
weights = {(d, x, y): s for d, x, y, s in row["edges"]}
proposal = np.array(row["rows"])
truth = (
    np.array(json.loads((a / "selection.json").read_text())["order"]).reshape(9, 9).T
)
assert sorted(proposal.ravel()) == list(range(81))


def edges(g):
    return {
        (axis, int(i), int(j))
        for axis, m in enumerate((g, g.T))
        for i, j in zip(m[:, :-1].ravel(), m[:, 1:].ravel())
    }


@lru_cache(None)
def load(k):
    y, x = np.argwhere(truth == k)[0]
    im = cv.imread(str(folder / f"Snap_{x + 23}_{y + 23}.bmp"), 0)
    assert im.shape == (1024, 1024)
    return im


def check(edge):
    direction, i, j = edge
    x, y = load(i), load(j)
    if direction:
        x, y = x.T, y.T
    c = cv.matchTemplate(x[:, -205:], y[48:-48, 5:75], cv.TM_CCOEFF_NORMED)
    return cv.minMaxLoc(c)[1]


def support(g):
    return {edge for edge in edges(g) if 0 not in edge[1:]}


for name, g in [("proposal", proposal), ("recorded", truth)]:
    print(
        name,
        "vacancy",
        (np.argwhere(g == 0)[0][::-1] + 1).tolist(),
        "saved fit",
        round(sum(weights[k] for k in edges(g)), 5),
    )
x, y = support(proposal), support(truth)
print("surviving neighbour pairs each", len(x), len(y), "shared", len(x & y))
for name, v in [("proposal only", x - y), ("recorded only", y - x), ("shared", x & y)]:
    scores = np.array([check(z) for z in sorted(v)])
    print(
        name,
        len(scores),
        "NCC min/median/max",
        np.percentile(scores, [0, 50, 100]).round(5),
        "at least 0.8",
        int(sum(scores >= 0.8)),
    )
