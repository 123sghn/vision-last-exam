"""Match moving ice mosaics, estimate local displacements, remove mean advection."""

import sys, json, itertools
from pathlib import Path
import numpy as np
import cv2 as cv


def load(w):
    cfg = json.loads((w / "station.json").read_text())
    p = np.array(cfg["base_xy"])
    steps = np.vstack(([0, 0], cfg["mean_steps_from_base"]))
    images = [cv.imread(str(w / (m + ".png")), 0) for m in ["base", "K", "M", "W"]]
    images = [
        cv.createCLAHE(clipLimit=9, tileGridSize=(10, 10)).apply(q) for q in images
    ]
    return images, p, steps


def patch(im, p, r):
    x, y = np.rint(p).astype(int)
    return im[y - r : y + r + 1, x - r : x + r + 1]


def bind(images, p, steps):
    center = p.mean(0)
    scores = np.empty((3, 3, 4))
    for i, step in enumerate(steps[1:]):
        for k, I in enumerate(images[1:]):
            for turn in range(4):
                J = np.rot90(I, -turn)
                parts = []
                for anchor in ([0, 0], [0, 120], [-120, 0], [120, 0], [0, -120]):
                    t = patch(images[0], center + anchor, 87)
                    w = patch(J, center + anchor + step, 108)
                    parts.append(
                        cv.minMaxLoc(cv.matchTemplate(w, t, cv.TM_CCOEFF_NORMED))[1]
                    )
                scores[i, k, turn] = np.median(parts)
    choices = []
    for order in itertools.permutations(range(3)):
        for turns in itertools.permutations(range(4), 3):
            vals = [scores[i, k, r] for i, (k, r) in enumerate(zip(order, turns))]
            choices.append((sum(vals), list(zip(order, turns))))
    return sorted(choices, reverse=True)


def displacements(x, y, points, prior, r, margin=32):
    delta = []
    for p in points:
        origin = np.rint(p)
        predicted = np.rint(p + prior)
        v = cv.matchTemplate(
            patch(y, predicted, r + margin), patch(x, origin, r), cv.TM_CCOEFF_NORMED
        )
        _, score, _, (ix, iy) = cv.minMaxLoc(v)
        delta.append(predicted - origin + np.array([ix, iy]) - margin)
    return np.array(delta)


def floes(points, candidates, mean_step):
    # Trace the two joins in the lead on the last pre-opening photograph.
    # Coordinates in the translating frame of the array (base map axes).
    xs = [320, 434, 510, 534, 544, 556, 588, 720]
    ys = [470, 505, 538, 564, 596, 620, 652, 814]
    south = points[:, 1] > np.interp(points[:, 0], xs, ys)
    field = np.empty_like(points)
    # Isolated template jumps across an opening are not material motion.
    # Estimate one local advection mode per bank and retain measurements
    # belonging to it. Fall back to the bank if every patch straddles it.
    for flag in [False, True]:
        region = south == flag
        mode = np.median(candidates[:, region].reshape(-1, 2), axis=0)
        for k in np.flatnonzero(region):
            v = candidates[:, k]
            v = v[np.linalg.norm(v - mode, axis=1) < 7]
            field[k] = np.median(v, 0) if len(v) else mode
    return field


def measure(I, p, D, order, radii=(32, 48, 64, 80, 96)):
    registered = [I[0]] + [np.rot90(I[k + 1], -r).copy() for k, r in order]
    now = p.copy()
    result = {}
    for i, name in enumerate("ABC"):
        probes = [
            displacements(registered[i], registered[i + 1], now, D[i + 1] - D[i], r)
            for r in radii
        ]
        now += (
            floes(now - D[i], np.array(probes), D[i + 1] - D[i])
            if i == 2
            else np.median(probes, axis=0)
        )
        rel = now - p - (now - p).mean(0)
        result[name] = [list(order[i])] + rel.round(5).tolist()
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    I, P, D = load(root)
    ranked = bind(I, P, D)
    answer = measure(I, P, D, ranked[0][1])
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
