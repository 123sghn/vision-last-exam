"""Estimate local deformation directly from hole contours."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

cv.setNumThreads(1)


def openings(im, threshold=21):
    _, green, red = cv.split(im)
    mask = cv.morphologyEx(
        (cv.subtract(red, green) > threshold).astype("uint8"),
        cv.MORPH_CLOSE,
        np.ones((5, 5), "uint8"),
    )
    contours, _ = cv.findContours(mask, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
    ans = []
    for c in contours:
        area = cv.contourArea(c, oriented=True)
        if 1200 < area < 7300:
            M = cv.moments(c)
            ans.append([M["m10"] / area, M["m01"] / area])
    return np.asarray(ans)


def track(file, threshold=21, drift=True):
    v = cv.VideoCapture(str(file))
    path = []
    prev = None
    for step in range(16):
        ok, im = v.read()
        assert ok
        pts = openings(im, threshold)
        if step:
            pred = path[-1].copy()
            if drift:
                levels = np.arange(100, 1000, 100)
                shifts = []
                for y in levels:

                    def band(img, y=y):
                        return img[y - 75 : y + 75, 200:-200, 2].astype(np.float32)

                    dx = cv.phaseCorrelate(band(prev), band(im))[0][0]
                    shifts.append(dx if abs(dx) < 100 else 0)
                pred[:, 0] += np.interp(pred[:, 1], levels, shifts)
            dist = cdist(pred, pts)
            i, j = linear_sum_assignment(np.minimum(dist, 55) ** 2)
            good = dist[i, j] < 55
            pred[i[good]] = pts[j[good]]
            pts = pred
        path.append(pts)
        prev = im
        for _ in range(11):
            assert v.grab()
    v.release()
    return np.array(path)


def locate(path):
    start = path[0]
    neighbors = np.argsort(cdist(start, start), axis=1)[:, 1:7]
    local = path[:, neighbors] - path[:, :, None]
    fit = np.linalg.pinv(local[0]) @ local
    residual = local - local[0] @ fit
    energy = (residual**2).sum(axis=(0, 2, 3))
    active = np.all((start >= [400, 250]) & (start <= [3600, 750]), axis=1)
    return start[np.argmax(np.where(active, energy, -1))].tolist()


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    path = track(workspace / "input.mp4")
    (workspace / "answer.json").write_text(json.dumps({"center": locate(path)}) + "\n")
