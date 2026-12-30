"""Sensitivity of the winner to contour threshold, drift and motion model."""

from pathlib import Path
import json
import runpy

import numpy as np
from scipy.spatial.distance import cdist

task = Path(__file__).resolve().parents[1]
film = task / "environment/assets/input.mp4"
solver = runpy.run_path(str(task / "solution/solve.py"))
truth = json.loads((task / "tests/gt.json").read_text())["center"]
rows = []
for threshold, drift in [
    (13, True),
    (18, True),
    (21, True),
    (25, True),
    (30, True),
    (21, False),
]:
    p = solver["track"](film, threshold, drift)
    start = p[0]
    inside = np.all((start >= [400, 250]) & (start <= [3600, 750]), axis=1)
    raw = np.sum((p - start) ** 2, axis=(0, 2))
    near = np.argsort(cdist(start, start), axis=1)[:, 1:7]
    local = p[:, near] - p[:, :, None]
    relative = np.sum((local - local[0]) ** 2, axis=(0, 2, 3))
    answers = {
        "total_motion": start[(raw * inside).argmax()],
        "relative_motion": start[(relative * inside).argmax()],
        "affine_residual": solver["locate"](p),
    }
    rows.append(
        dict(
            threshold=threshold,
            drift=drift,
            error_px={
                k: float(np.linalg.norm(np.asarray(v) - truth))
                for k, v in answers.items()
            },
        )
    )
print(json.dumps(rows, indent=2))
