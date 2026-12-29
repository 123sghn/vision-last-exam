"""Independent source-data calculation and video-only agreement check."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from straighten import simplify

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path.insert(0, str(TASK / "solution"))
from solve import read_clip, solve


def physical_answer(path, pins, reverse):
    def bends(removal=None):
        labels = [k for k in pins if k != removal]
        points = np.array([pins[k] for k in labels], dtype=float)
        return [labels[i] for i in simplify(path, points, rev=reverse)]
    route = bends()
    release = {}
    for k in route:
        new = bends(k)
        lost = [j for j in route if j != k and j not in new]
        if lost:
            release[k] = lost
    return dict(bends=route, release=release)


if __name__ == "__main__":
    info = json.loads((HERE / "registration.json").read_text())
    gt = json.loads((TASK / "tests/gt.json").read_text())
    samples = np.loadtxt(HERE / "measurements.csv", delimiter=",", skiprows=1)
    assert np.array_equal(samples[:, 0], np.rint(3078 + np.arange(640)*200/30))
    raw = cv.perspectiveTransform(samples[:, None, 1:].copy(), np.array(info["matrix"]))
    path = (raw[:, 0] - [0, 90]) * 1.5
    path[[0, -1]] = info["ends"]
    pins = info["pins"]
    for reverse in (False, True):
        assert physical_answer(path, pins, reverse) == gt
    detected, track = read_clip(TASK / "environment/assets/input.mp4")
    assert all(tuple(pt) == detected[k] for k, pt in pins.items())
    assert solve(detected, track) == gt
    err = np.linalg.norm(np.array(track[1:-1]) - path, axis=1)
    print("Both contraction directions and the pixel oracle agree.")
    print("Pixel differences (median, max)", np.median(err), max(err))
    # Minimum over entire segments, including the intervals between samples.
    left, delta = path[:-1], np.diff(path, axis=0)
    den = np.sum(delta**2, axis=1)
    clearance = float("inf")
    for pt in pins.values():
        t = np.sum((pt-left)*delta, axis=1) / np.where(den > 0, den, 1)
        near = left + np.clip(t, 0, 1)[:, None] * delta
        clearance = min(clearance, np.linalg.norm(near-pt, axis=1).min())
    print("Minimum reference segment-to-pin distance", clearance)
    assert max(err) < clearance
    for label, route in [("source", path), ("pixels", np.array(track[1:-1]))]:
        route[[0,-1]] = info["ends"]
        for n in (15, 30, 60):
            count = 0
            for i in range(n):
                indices = np.unique(np.r_[0, np.arange(i,len(route),n), len(route)-1])
                try:
                    count += solve(pins, route[indices].tolist()) == gt
                except AssertionError:
                    pass  # Thinned path no longer satisfies the ordered-cut property.
            print(label, "stride", n, "correct", count, "of", n)
