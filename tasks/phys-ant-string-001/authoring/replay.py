from pathlib import Path
import runpy
import json
import cv2 as cv
import numpy as np
from straighten import simplify

directory = Path(__file__).resolve().parent
root = directory.parent
sol = runpy.run_path(str(root / "solution/solve.py"))
target = json.loads((root / "tests/gt.json").read_text())
info = json.loads((directory / "registration.json").read_text())
measurements = np.loadtxt(directory / "measurements.csv", delimiter=",", skiprows=1)
fitted = (
    cv.perspectiveTransform(measurements[:, None, 1:].copy(), np.array(info["matrix"]))[
        :, 0
    ]
    - [0, 90]
) * 1.5
fitted[[0, -1]] = info["ends"]
visual, pegs = sol["read"](root / "environment/assets/input.mp4")
assert {k: list(v) for k, v in pegs.items()} == info["pins"]
labels = list(pegs)
points = np.array(list(pegs.values()), dtype=float)
for name, a in [("registered", fitted), ("video", visual)]:
    steps = sol["history"](a, pegs)
    reverse = [
        "".join(labels[i] for i in simplify(a[: j + 1], points, rev=True))
        for j in range(len(a))
    ]
    assert steps == reverse
    assert all(sol["recaught"](steps, k) == target for k in range(2, 8))
    print(name, len(steps), "prefixes agree", sol["recaught"](steps), flush=True)
    print("final contacts", steps[-1])
    # Closest point on any segment to any pin.
    u = a[1:] - a[:-1]
    rel = points[None, :, :] - a[:-1, None, :]
    t = (rel * u[:, None, :]).sum(axis=2) / np.maximum(1e-12, (u * u).sum(axis=1))[
        :, None
    ]
    off = rel - t.clip(0, 1)[:, :, None] * u[:, None, :]
    print("path clearance", np.linalg.norm(off, axis=2).min())
    for stride in [5, 10, 15, 20, 30]:
        success = same_end = 0
        for offset in range(stride):
            idx = np.unique([0, *range(offset, len(a), stride), len(a) - 1])
            sampled = np.column_stack(
                [np.interp(np.arange(len(a)), idx, coord[idx]) for coord in a.T]
            )
            estimate = sol["history"](sampled, pegs)
            success += sol["recaught"](estimate) == target
            same_end += estimate[-1] == steps[-1]
        print(
            "step",
            stride,
            "correct final shapes",
            same_end,
            "correct answers",
            success,
            "of",
            stride,
            flush=True,
        )
