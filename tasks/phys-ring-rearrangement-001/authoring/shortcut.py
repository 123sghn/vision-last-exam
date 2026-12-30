from pathlib import Path
import json
import runpy

import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist


def evaluate(t, save):
    cv.setNumThreads(1)
    cap = cv.VideoCapture(str(t / "environment/assets/input.mp4"))
    frames = []
    for i in range(16):
        ok, im = cap.read()
        assert ok
        if i == 0:
            first = im.copy()
        frames.append(cv.cvtColor(im, cv.COLOR_BGR2GRAY))
        for _ in range(11):
            cap.grab()
    cap.release()
    init = runpy.run_path(str(t / "solution/solve.py"))["openings"]
    # Only the detector in the first photograph is shared with the reference.
    # The tracker uses default pyramidal LK apart from window size and depth.
    # The rule below uses no affine residual calculation or hidden coordinates.
    preds = []
    for size in range(15, 96, 4):
        for threshold in [13, 18, 21, 25, 30]:
            x = np.float32(init(first, threshold))
            path = [x]
            valid = np.ones(len(x), dtype=bool)
            for a, b in zip(frames, frames[1:]):
                y, m, _ = cv.calcOpticalFlowPyrLK(
                    a, b, path[-1], None, winSize=(size, size), maxLevel=4
                )
                valid &= m.ravel().astype(bool)
                path.append(y)
            near = cdist(x, x).argsort(1)[:, 1:7]
            ok = (
                valid
                & valid[near].all(1)
                & (x >= [400, 250]).all(1)
                & (x <= [3600, 750]).all(1)
            )
            path = np.stack(path)
            vectors = path[:, near] - path[:, :, None]
            energy = np.square(vectors - vectors[0]).sum(axis=(0, 2, 3))
            best = int(np.argmax(np.where(ok, energy, -1)))
            preds.append(
                dict(window=size, threshold=threshold, center=x[best].tolist())
            )
    # Score every setting after all guesses are frozen.
    grader = runpy.run_path(str(t / "tests/evaluate.py"))
    truth = json.loads((t / "tests/gt.json").read_text(), parse_float=grader["Decimal"])
    for p in preds:
        p["reward"] = int(
            grader["matches"](
                json.loads(
                    json.dumps(dict(center=p["center"])), parse_float=grader["Decimal"]
                ),
                truth,
            )
        )
    num = sum(p["reward"] for p in preds)
    bins = {
        w: sum(p["reward"] for p in preds if p["window"] == w) for w in range(15, 96, 4)
    }
    result = dict(
        seen_prior_result="5/15 in the 19,35,55 pixel pilot with the same five thresholds",
        scores=bins,
        passed=num,
        total=len(preds),
        details=preds,
    )
    print(num, len(preds), bins)
    save.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    import sys

    evaluate(Path(sys.argv[1]), Path(sys.argv[2]))
