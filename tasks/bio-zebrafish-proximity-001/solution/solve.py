"""Track corresponding head patches and optimize a chronological circuit."""

from pathlib import Path
import json
from itertools import permutations
import sys

import cv2 as cv
import numpy as np

# Coarse paired pixel landmarks in A-E order, measured in each panel
# separately from its top left, before downsampling. See authoring/verify.py
# for the 2D annotation source and rounding. Time zero follows the title.
KEYS = {
    0: [
        [336, 468, 348, 84],
        [432, 480, 456, 132],
        [336, 228, 408, 108],
        [192, 432, 216, 96],
        [228, 264, 288, 60],
    ],
    90: [
        [564, 480, 588, 144],
        [420, 420, 432, 204],
        [240, 492, 228, 108],
        [408, 516, 420, 60],
        [168, 372, 204, 60],
    ],
    180: [
        [648, 504, 684, 120],
        [360, 228, 396, 216],
        [624, 312, 672, 108],
        [672, 504, 720, 84],
        [204, 504, 180, 72],
    ],
    270: [
        [348, 492, 360, 108],
        [576, 240, 612, 84],
        [708, 420, 744, 120],
        [756, 204, 780, 132],
        [456, 504, 480, 72],
    ],
    360: [
        [504, 516, 540, 72],
        [504, 444, 540, 144],
        [264, 408, 288, 84],
        [504, 108, 516, 468],
        [732, 408, 780, 96],
    ],
    409: [
        [756, 432, 804, 120],
        [432, 456, 444, 180],
        [408, 504, 420, 120],
        [492, 204, 492, 552],
        [912, 336, 936, 132],
    ],
}


def frames(path):
    cv.setNumThreads(1)
    cap = cv.VideoCapture(str(path))
    for _ in range(36):
        assert cap.grab()
    data = []
    for _ in range(410):
        ok, f = cap.read()
        assert ok
        # Place the two views in a single grayscale buffer.
        both = np.vstack([f[y : y + 588, 15:1065] for y in (62, 718)])
        data.append(
            cv.cvtColor(
                cv.resize(both, (525, 588), interpolation=cv.INTER_AREA),
                cv.COLOR_BGR2GRAY,
            )
        )
    cap.release()
    return data


def follow(images, pts):
    offset = np.float32([0, 0, 0, 588])
    p = ((np.float32(pts) + offset) / 2).reshape(-1, 2)
    values = [p]
    for a, b in zip(images, images[1:]):
        q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, p, None, winSize=(19, 19), maxLevel=2)
        p = np.where(
            ok.astype(bool) & (np.linalg.norm(q - p, axis=1, keepdims=True) < 25), q, p
        )
        values.append(p)
    return 2 * np.stack(values).reshape(-1, 5, 4) - offset


def tracks(images, keys):
    path = []
    indices = sorted(keys)
    for a, b in zip(indices, indices[1:]):
        seq = images[a : b + 1]
        forward = follow(seq, keys[a])
        backward = follow(seq[::-1], keys[b])[::-1]
        t = np.linspace(0, 1, b - a + 1)[:, None, None]
        path.extend(((1 - t) * forward + t * backward)[:-1])
    path.append(keys[indices[-1]])
    return np.array(path)


def circuit(xy):
    # Orthographic approximation using the two 4 cm bars.
    xyz = xy[:, :, [0, 1, 3]] * 4 / [154, 154, 156]
    delta = xyz[:, :, None, :] - xyz[:, None, :, :]
    d2 = (delta**2).sum(axis=3)
    c = np.cumsum(d2, axis=0)
    c = np.concatenate([np.zeros_like(c[:1]), c])
    rms = np.sqrt((c[30:] - c[:-30]) / 30)
    order = np.array(list(permutations(range(5))))
    # Each column describes one order. At step k the row number is
    # the possible start frame of that leg, offset by k*30 frames.
    cost = rms[:, order[:, 0], order[:, 1]]
    for k in range(1, 5):
        best = np.minimum.accumulate(cost, axis=0)
        cost = best[:-30] + rms[30 * k :, order[:, k], order[:, (k + 1) % 5]]
    score = cost.min(axis=0)
    rank = score.argsort()
    return (
        ["ABCDE"[j] for j in order[rank[0]]],
        score[rank[0]],
        score[rank[1]] - score[rank[0]],
    )


if __name__ == "__main__":
    work = Path(sys.argv[1])
    result, _, _ = circuit(tracks(frames(work / "input.mp4"), KEYS))
    (work / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf8")
