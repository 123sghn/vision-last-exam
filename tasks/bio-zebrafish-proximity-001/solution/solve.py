"""Estimate head separations from the two recorded views, using visual landmarks."""
import json
import sys
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np


# Manually read keyframes, in screen pixels, to resolve identity across turns
# and overlaps. Each row follows A through E. Entries contain overhead (x, y)
# and front (x, y) coordinates. Frame indices count from zero in input.mp4.
LANDMARKS = {
    48: [(543, 221, 554, 1020), (373, 388, 426, 850), (523, 395, 551, 810),
         (233, 593, 256, 859), (494, 614, 517, 812)],
    98: [(480, 187, 493, 1114), (220, 344, 301, 824), (542, 489, 565, 828),
         (318, 580, 333, 839), (540, 610, 565, 797)],
    126: [(446, 171, 465, 1158), (148, 341, 241, 821), (468, 500, 495, 861),
          (360, 602, 375, 815), (582, 567, 599, 811)],
    160: [(419, 149, 440, 1190), (154, 480, 215, 826), (429, 525, 457, 874),
          (423, 606, 440, 812), (656, 499, 664, 821)],
    220: [(411, 232, 420, 1264), (237, 563, 261, 838), (392, 551, 419, 875),
          (568, 572, 584, 822), (795, 392, 779, 850)],
    264: [(409, 267, 412, 1281), (323, 591, 342, 855), (336, 550, 358, 913),
          (707, 519, 717, 856), (872, 418, 849, 866)],
    310: [(394, 304, 395, 1291), (478, 592, 494, 845), (297, 550, 314, 921),
          (826, 558, 834, 874), (936, 471, 922, 876)],
    364: [(397, 371, 391, 1290), (618, 597, 636, 860), (278, 440, 316, 867),
          (914, 593, 928, 908), (951, 584, 973, 954)],
    406: [(404, 409, 395, 1292), (738, 553, 743, 860), (278, 302, 340, 845),
          (958, 569, 972, 916), (875, 549, 913, 1003)],
}


def bar_width(image, y):
    # Endpoint ticks extend vertically past the thin yellow line.
    band = image[y - 12:y + 13, 900:]
    b, g, r = cv2.split(band)
    yellow = (r > 190) & (g > 165) & (b < 175)
    ticks = np.flatnonzero(yellow.sum(axis=0) > 10)
    left, right = np.split(ticks, [np.argmax(np.diff(ticks)) + 1])
    return right.mean() - left.mean()


def follow(frames, start):
    # Track ten patches simultaneously in the stacked grayscale images.
    points = np.float32(LANDMARKS[start]).reshape(-1, 2)
    path = [points]
    for prev, curr in zip(frames, frames[1:]):
        points, status, _ = cv2.calcOpticalFlowPyrLK(
            prev, curr, points, None, winSize=(31, 31), maxLevel=2
        )
        if not status.all():
            raise RuntimeError("Lost a head landmark")
        path.append(points)
    return np.stack(path).reshape(-1, 5, 4)


def measure(filename):
    video = cv2.VideoCapture(str(filename))
    frames = []
    # Skip the freeze, then retain one copy of each slow-motion frame.
    for t in range(max(LANDMARKS) + 1):
        ok, image = video.read()
        if not ok:
            raise RuntimeError("Could not decode input.mp4")
        if t == 0:
            top, front = (bar_width(image, y) for y in (36, 706))
        if t < min(LANDMARKS) or t % 2:
            continue
        frames.append(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    video.release()

    # Blend forward and backward tracks inside each landmark interval.
    trajectory = []
    keys = sorted(LANDMARKS)
    for a, b in zip(keys, keys[1:]):
        section = frames[(a - keys[0]) // 2:(b - keys[0]) // 2 + 1]
        forward = follow(section, a)
        backward = follow(section[::-1], b)[::-1]
        u = np.linspace(0, 1, len(section))[:, None, None]
        trajectory.extend(((1 - u) * forward + u * backward)[:-1])
    trajectory.append(LANDMARKS[keys[-1]])
    return np.array(trajectory)[:, :, [0, 1, 3]] * (4 / np.array([top, top, front]))


def solve(heads):
    result = []
    for i, j in combinations(range(5), 2):
        delta = heads[:, i] - heads[:, j]
        distances = np.linalg.norm(delta, axis=1)
        k = np.argmin(distances)
        if distances[k] < 4:
            first, second = (i, j) if delta[k, 2] < 0 else (j, i)
            result.append("ABCDE"[first] + "ABCDE"[second])
    return sorted(result)


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    heads = measure(workspace / "input.mp4")
    (workspace / "answer.json").write_text(json.dumps(solve(heads)) + "\n")
