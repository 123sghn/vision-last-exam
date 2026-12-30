import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(1)


def motion(A, B):
    mask = np.zeros_like(A)
    mask[520:696] = 255
    mask[63:86] = 255
    u = cv.goodFeaturesToTrack(A, 500, 0.003, 8, mask=mask)
    v, ok, err = cv.calcOpticalFlowPyrLK(A, B, u, None, winSize=(21, 21), maxLevel=4)
    before = u[ok.ravel() > 0]
    after = v[ok.ravel() > 0]
    warp, m = cv.estimateAffinePartial2D(
        before, after, method=cv.RANSAC, ransacReprojThreshold=2.8
    )
    return np.vstack((warp, [0, 0, 1]))


def get_movie(w):
    cap = cv.VideoCapture(str(w / "input.mp4"))
    warps = [np.eye(3)]
    prev = None
    for i in range(int(cap.get(7))):
        ok, frame = cap.read()
        assert ok
        im = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        if i:
            warps.append(motion(prev, im) if i != 214 else np.eye(3))
        prev = im
        yield i, frame, warps[-1]


WINDOWS = [
    (8, 12, 49, 53),
    (57, 61, 74, 78),
    (81, 85, 121, 125),
    (162, 166, 200, 204),
    (228, 232, 270, 274),
    (278, 282, 291, 295),
    (315, 319, 340, 344),
]


def fit(motions, periods, vis, share_gravity=True):
    """Estimate acceleration from the two visible bursts of each free flight."""
    runs = []
    for a, b, c, e in periods:
        transforms = {a: np.eye(3)}
        for i in range(a + 1, e + 1):
            transforms[i] = motions[i] @ transforms[i - 1]
        train = [i for i in range(a, e + 1) if i in vis and not b <= i <= c]
        samples = np.array(
            [np.linalg.solve(transforms[j], np.r_[vis[j], 1])[:2] for j in train]
        )
        t = np.array(train) - (a + e) / 2
        curvature = np.polyfit(t, samples, 2)[0]
        runs.append((a, b, c, e, transforms, samples, t, curvature))

    # Projected gravity is similar across the two rallies. The median reduces
    # sensitivity to an unreliable endpoint velocity or a change in depth.
    common = np.median([run[-1][1] for run in runs])
    result = []
    for a, b, c, e, transforms, samples, t, curvature in runs:
        if share_gravity:
            curvature = np.array([curvature[0], common])
        velocity, offset = np.polyfit(t, samples - np.outer(t * t, curvature), 1)
        block = []
        for j in range(b, c + 1):
            r = j - (a + e) / 2
            point = curvature * r * r + velocity * r + offset
            block.append((transforms[j] @ np.r_[point, 1])[:2])
        result.append(np.array(block))
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    windows = WINDOWS
    seen = json.loads(Path(__file__).with_name("visible.json").read_text())
    pos = {int(k): v for k, v in seen.items()}
    assert all(not any(b <= i <= c for _, b, c, _ in windows) for i in pos)
    M = [motion for _, _, motion in get_movie(root)]
    prediction = fit(M, windows, pos)
    (root / "answer.json").write_text(
        json.dumps({k: x.tolist() for k, x in zip("ABCDEFG", prediction)}) + "\n"
    )
