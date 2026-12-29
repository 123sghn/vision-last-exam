"""Recover this clip's pin constraints from pixels, then tighten and remove each bend."""
import json
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

# Manual readings of the fixed overlays, in screen coordinates.
START, END = (122, 342), (1360, 645)
LETTERS_LEFT_TO_RIGHT = "TBWSCJUKDQGOHVFPNLRAEXMI"


def green(frame):
    return cv.subtract(frame[:, :, 1], frame[:, :, 2])


def read_clip(path):
    cap = cv.VideoCapture(str(path))
    ok, first = cap.read()
    assert ok
    b, g, r = cv.split(first)
    rings = ((b < 155) & (g > 155) & (r > 185)).astype(np.uint8)
    contours = cv.findContours(rings, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)[0]
    centers = sorted(tuple(map(round, cv.fitEllipse(c)[0]))
                     for c in contours if cv.contourArea(c) > 600)
    assert len(centers) == 24 and len({x for x, y in centers}) == 24
    pins = dict(zip(LETTERS_LEFT_TO_RIGHT, centers))
    layers = [green(first)]
    for step in (330, 639):
        cap.set(cv.CAP_PROP_POS_FRAMES, step)
        layers.append(green(cap.read()[1]))
    background = np.median(layers, axis=0).astype(np.uint8)
    cap.set(cv.CAP_PROP_POS_FRAMES, 0)
    x, y = START
    trace = [START]
    for _ in range(640):
        ok, frame = cap.read()
        assert ok
        left, top = max(0, x - 76), max(0, y - 76)
        patch = np.s_[top:y+77, left:x+77]
        fg = cv.subtract(green(frame[patch]), background[patch])
        response = cv.boxFilter(fg, cv.CV_32F, (49, 49))
        dx, dy = cv.minMaxLoc(response[50:-50, 50:-50])[3]
        x, y = left + dx + 50, top + dy + 50
        trace.append((x, y))
    cap.release()
    return pins, trace + [END]


def constraints(pins, path):
    # Represent a crossing by a pin, the top/bottom half-ray and direction.
    # Use half-open x intervals so vertices on a cut are counted once.
    stack = []
    for (x, y), (u, v) in zip(path, path[1:]):
        cuts = []
        for label, (a, b) in pins.items():
            if min(x, u) <= a < max(x, u):
                t = (a - x) / (u - x)
                cuts.append((t, label, y + t * (v-y) > b))
        direction = 1 if u > x else -1
        for _, label, below in sorted(cuts):
            if stack and stack[-1] == (label, below, -direction):
                stack.pop()
            else:
                stack.append((label, below, direction))
    # This property is measured, and is not assumed for arbitrary routes.
    assert [t[0] for t in stack] == sorted(pins, key=lambda k: pins[k][0])
    assert all(d == 1 for _, _, d in stack)
    return {k: (1 if below else -1) for k, below, _ in stack}


def tighten(pins, path):
    side = constraints(pins, path)
    keys = [None, *side, None]
    pts = [START, *(pins[k] for k in side), END]
    best = [(0.0, [])]
    for j, (u, v) in enumerate(pts[1:], 1):
        options = []
        for i, (x, y) in enumerate(pts[:j]):
            # Each straight chord must pass every intervening cut on its required side.
            for m in range(i+1, j):
                a, b = pts[m]
                if side[keys[m]] * ((y-b)*(u-x) + (a-x)*(v-y)) < 0:
                    break
            else:
                length, route = best[i]
                options.append((length+math.hypot(u-x, v-y), route+[keys[j]]))
        best.append(min(options, key=lambda t: t[0]))
    return best[-1][1][:-1]


def solve(pins, path):
    bends = tighten(pins, path)
    released = {}
    for k in bends:
        remaining = {p: xy for p, xy in pins.items() if p != k}
        after = tighten(remaining, path)
        lost = [t for t in bends if t != k and t not in after]
        if lost:
            released[k] = lost
    return {"bends": bends, "release": released}


if __name__ == "__main__":
    ws = Path(sys.argv[1])
    answer = solve(*read_clip(ws / "input.mp4"))
    (ws / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
