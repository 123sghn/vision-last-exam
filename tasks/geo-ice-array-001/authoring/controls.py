import json
import runpy
from pathlib import Path

import numpy as np

t = Path(__file__).resolve().parents[1]
w = t / "environment/assets"
g = json.loads((t / "tests/gt.json").read_text())
s = runpy.run_path(str(t / "solution/solve.py"))

I, P, D = s["load"](w)
ranked = s["bind"](I, P, D)
order = ranked[0][1]
truth = np.array([g[k][1:] for k in "ABC"])
assert [g[k][0] for k in "ABC"] == [list(z) for z in order]


def stats(v):
    err = np.linalg.norm(v - truth, axis=2)
    rms = np.sqrt(np.mean(err**2))
    return dict(
        rms_px=round(float(rms), 4),
        max_px=round(float(err.max()), 4),
        within8=int((err <= 8).sum()),
        worst_date="ABC"[int(np.argmax(err)) // 33],
        station_1based=int(np.argmax(err)) % 33 + 1,
        passes=bool(rms <= 3),
    )


def evaluate(radii):
    v = s["measure"](I, P, D, order, radii)
    return stats(np.array([v[k][1:] for k in "ABC"]))


radii = [32, 48, 64, 80, 96]
X = np.c_[P, np.ones(len(P))]
result = dict(
    best=ranked[:2],
    registered=s["bind"](I, P, D)[0][1],
    null=stats(0),
    affine_fit_to_truth=stats(
        [X @ np.linalg.lstsq(X, y, rcond=None)[0] for y in truth]
    ),
    solver=evaluate(radii),
)
s["measure"].__globals__["floes"] = lambda p, candidates, prior: np.median(
    candidates, axis=0
)
result.update(
    median=evaluate(radii),
    one_scale={
        r: evaluate([r])
        for r in sorted(set(range(22, 122, 11)) | set(range(25, 121, 5)))
    },
)
print(json.dumps(result, indent=2))
