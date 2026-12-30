"""Track the load and update the taut string after each frame."""

from pathlib import Path
import cv2 as cv
import numpy as np
import json
import itertools
import sys

# Labels and fixed endpoints transcribed from the supplied recording.
LANDMARKS = "TBWSCJUKDQGOHVFPNLRAEXMI"
START = (122, 342)
END = (1360, 645)


def read(video, level=14):
    cap = cv.VideoCapture(str(video))
    ok, image = cap.read()
    assert ok
    b, g, r = cv.split(image)
    mask = ((b < 155) & (g > 155) & (r > 185)).astype(np.uint8)
    centers = sorted(
        tuple(map(round, cv.fitEllipse(c)[0]))
        for c in cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)[0]
        if cv.contourArea(c) > 600
    )
    assert len(centers) == 24
    green = lambda im: cv.subtract(im[:, :, 1], im[:, :, 2])
    layers = []
    for i in [0, 330, 639]:
        cap.set(cv.CAP_PROP_POS_FRAMES, i)
        layers.append(green(cap.read()[1]))
    bg = np.median(layers, axis=0).astype(np.uint8)
    cap.set(cv.CAP_PROP_POS_FRAMES, 0)
    path = []
    x, y = START
    for _ in range(640):
        ok, f = cap.read()
        assert ok
        x0, y0 = round(x) - 48, round(y) - 48
        roi = np.s_[y0 : y0 + 97, x0 : x0 + 97]
        ys, xs = np.where(cv.subtract(green(f[roi]), bg[roi]) > level)
        if len(xs) >= 20:
            x, y = x0 + float(xs.mean()), y0 + float(ys.mean())
        path.append((x, y))
    cap.release()
    path[0], path[-1] = START, END
    return np.asarray(path, dtype=float), dict(zip(LANDMARKS, centers))


def orient(a, b, c):
    return (b[0] - a[0]) * (c[..., 1] - a[1]) - (b[1] - a[1]) * (c[..., 0] - a[0])


def history(path, pegs):
    """Keep the taut prefix. Tighten the newly swept triangle on every update."""
    labels = list(pegs)
    pins = np.array(list(pegs.values()), dtype=float)
    points = np.vstack((pins, path))
    origin = len(pins)
    idx = [origin]
    turns = [0]
    frames = [""]
    for j in range(origin + 1, len(points)):
        idx.append(j)
        turns.append(0)
        i = len(idx) - 2
        while i > 0:
            a, b, c = idx[i - 1 : i + 2]
            A, B, C = points[[a, b, c]]
            side = np.sign(orient(A, B, C))
            if b < origin and side * turns[i] > 0:
                break
            # The old endpoint can move directly to the chord unless the
            # swept triangle encloses a peg. Keep the exposed hull chain.
            inside = np.ones(origin, dtype=bool)
            for u, v in ((A, B), (B, C), (C, A)):
                inside &= side * orient(u, v, pins) > 1e-7
            interior = np.flatnonzero(inside)
            if not len(interior):
                idx.pop(i)
                turns.pop(i)
            else:
                ids = [a, *interior, c]
                hull = [
                    ids[q]
                    for q in cv.convexHull(
                        points[ids].astype(np.float32), returnPoints=False
                    ).ravel()
                ]
                m = hull.index(a)
                hull = hull[m:] + hull[:m]
                if hull[1] == c:
                    hull = hull[:1] + hull[:0:-1]
                assert hull[-1] == c
                chain = hull[1:-1]
                idx[i : i + 1] = chain
                turns[i : i + 1] = [side] * len(chain)
            i -= 1
        frames.append("".join(labels[q] for q in idx[1:-1]))
    return frames


def recaught(frames, minimum=5):
    result = []
    for label in dict.fromkeys(frames[-1]):
        intervals = []
        start = 0
        for state, items in itertools.groupby(frames, key=lambda s: label in s):
            seq = list(items)
            intervals.append((state, start, start + len(seq)))
            start += len(seq)
        for i in range(1, len(intervals) - 1):
            before, gap, after = intervals[i - 1 : i + 2]
            if gap[0] or min(b - a for _, a, b in (before, gap, after)) < minimum:
                continue
            if set.intersection(*(set(f) for f in frames[gap[1] : gap[2]])):
                result.append(label)
                break
    return result


if __name__ == "__main__":
    ws = Path(sys.argv[1])
    route, pegs = read(ws / "input.mp4")
    (ws / "answer.json").write_text(json.dumps(recaught(history(route, pegs))) + "\n")
