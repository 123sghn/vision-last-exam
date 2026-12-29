"""Worked reading using a calibration trace from a separate performance per card.
No timings, labels or tracks from the delivered clips are stored here.
"""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent


def scans(movie):
    cap = cv.VideoCapture(str(movie))
    data = np.empty((24, 225, 42, 52), np.uint8)
    for i in range(24):
        for j in range(225):
            ok, f = cap.read()
            assert ok
            data[i, j] = cv.resize(
                f[68:488, 16:536, 0], (52, 42), interpolation=cv.INTER_AREA
            )
    cap.release()
    return data


def trace(frames):
    # Sample mean signal on a grid along the lips, upper airway and tongue.
    # Remove the stationary anatomy, then group 5 successive 12 ms frames.
    n = len(frames)
    samples = (
        frames[:, :, 6:34, 4:48].reshape(n, 45, 5, 7, 4, 11, 4).mean(axis=(2, 4, 6))
    )
    x = samples.reshape(n, 45, 77)
    return np.round(x - x.mean(axis=1, keepdims=True)).astype(np.int16)


def costs(obs, bank):
    m, n, d = obs.shape
    dist = (
        cdist(obs.reshape(-1, d), bank.reshape(-1, d))
        .reshape(m, n, m, n)
        .transpose(1, 3, 0, 2)
    )
    # Monotone alignment accommodates speaking rate variation.
    prev = np.full((n + 1, m, m), np.inf)
    prev[0] = 0.0
    for i in range(n):
        now = np.full_like(prev, np.inf)
        for j in range(n):
            now[j + 1] = dist[i, j] + np.minimum(
                np.minimum(prev[j], prev[j + 1]), now[j]
            )
        prev = now
    return prev[-1]


def classify(cost):
    i, j = linear_sum_assignment(cost)
    total = cost[i, j].sum()
    margins = []
    for a, b in zip(i, j):
        alt = cost.copy()
        alt[a, b] = np.inf
        margins.append(alt[linear_sum_assignment(alt)].sum() - total)
    print("Total cost and assignment gap", total, min(margins))
    assert min(margins) > 0
    return [chr(65 + v) for v in j]


def references():
    return np.loadtxt(HERE / "first-take.csv", delimiter=",", dtype=np.int16).reshape(
        24, 45, 77
    )


def main(work):
    observed = trace(scans(work / "input.mp4"))
    labels = classify(costs(observed, references()))
    (work / "answer.json").write_text(json.dumps(dict(phrases=labels)) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
