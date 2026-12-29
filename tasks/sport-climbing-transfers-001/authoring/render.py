"""Rebuild the silent task video from the two published green-route recordings."""
from pathlib import Path
import json
import subprocess
import sys

import cv2 as cv
import numpy as np

# A single draw without replacement using secrets.SystemRandom.sample.
IDS = (17, 7, 18, 19, 13, 12, 14, 6, 9, 10, 15, 8, 5, 4, 11)
PANELS = (("p1", 0, 4706), ("p2a", 300, 1665))
LENGTH = 1177


def features(frame, detector):
    pts, descriptors = detector.detectAndCompute(cv.cvtColor(frame[:960], cv.COLOR_BGR2GRAY), None)
    return np.float32([k.pt for k in pts]), descriptors


def register(path, n):
    video = cv.VideoCapture(str(path))
    detector = cv.SIFT_create(nfeatures=1200)
    ok, frame = video.read()
    assert ok
    ref, desc = features(frame, detector)
    steps, transforms = [0], [np.eye(3)]
    for t in range(1, n):
        assert video.grab()
        if t % 20 and t != n - 1:
            continue
        ok, frame = video.retrieve()
        assert ok
        src, d = features(frame, detector)
        matches = [a for a, b in cv.BFMatcher().knnMatch(d, desc, k=2) if a.distance < .73 * b.distance]
        u = np.float32([src[m.queryIdx] for m in matches])
        v = np.float32([ref[m.trainIdx] for m in matches])
        matrix, mask = cv.findHomography(u, v, cv.RANSAC, 2.)
        assert mask.sum() > 25
        steps.append(t)
        transforms.append(matrix)
    video.release()
    columns = np.asarray(transforms).reshape(-1, 9).T
    return np.array([np.interp(np.arange(n), steps, c) for c in columns]).T.reshape(-1, 3, 3)


def centers(folder):
    records = json.loads((folder / "green_routeAnnotation.json").read_text())["holds"]
    return np.array([[(r["topLeftCorner"][d] + r["bottomRightCorner"][d]) // 2
                      for d in "xy"] for r in records])


def mark(panel, xy):
    for i, h in enumerate(IDS):
        label = chr(65 + i)
        x, y = np.rint(xy[h]).astype(int)
        sign = -1 if h in {4, 9, 10, 11, 12, 14, 18} else 1
        radius = 14 if h in {5, 7, 9, 10, 12, 17} else 35 if h == 11 else 24
        badge = x + sign * (radius + 25), y
        ink, paper = (29, 25, 15), (99, 238, 255)
        for color, width in [(ink, 4), (paper, 2)]:
            cv.circle(panel, (x, y), radius, color, width, cv.LINE_AA)
            cv.line(panel, (x + sign * radius, y), badge, color, width, cv.LINE_AA)
        cv.circle(panel, badge, 16, ink, -1, cv.LINE_AA)
        cv.circle(panel, badge, 16, paper, 1, cv.LINE_AA)
        w = cv.getTextSize(label, 0, .64, 2)[0][0]
        cv.putText(panel, label, (badge[0] - w//2, y+7), 0, .64, paper, 2, cv.LINE_AA)


def render(root, destination, cache=None):
    cv.setNumThreads(3)
    maps = np.full((840, 972, 3), [48, 35, 16], np.uint8)
    images = maps.copy()
    state = []
    for i, (name, start, end) in enumerate(PANELS):
        path = root / name / "green.mp4"
        matrices = np.load(cache / f"h{i}.npy") if cache else register(path, end + 1)
        v = cv.VideoCapture(str(path))
        assert v.get(cv.CAP_PROP_FRAME_COUNT) == len(matrices) == end + 1
        points = centers(path.parent)
        offset = np.array([points[11, 0] - 200, points[19, 1] - 90])
        transform = np.diag([1.2, 1.2, 1.])
        transform[:2, 2] = -1.2 * offset
        ok, f = v.read()
        assert ok
        view = slice(492 * i, 492 * i + 480)
        maps[:, view] = cv.warpPerspective(f, transform, (480, 840))
        mark(maps[:, view], 1.2 * (points - offset))
        state.append([v, 0, view, transform @ matrices])

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", "972x840", "-r", "25", "-i", "-", "-c:v", "libx264", "-threads", "4",
           "-preset", "veryfast", "-crf", "18", "-map_metadata", "-1", "-an",
           "-movflags", "+faststart", "-pix_fmt", "yuv420p", str(destination)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for _ in range(75):
        proc.stdin.write(maps.tobytes())
    for j in range(LENGTH):
        for i, (_, start, end) in enumerate(PANELS):
            v, previous, view, matrices = state[i]
            k = start + round((end - start) * j / (LENGTH - 1))
            for _ in range(k - previous):
                assert v.grab()
            state[i][1] = k
            ok, f = v.retrieve()
            assert ok
            images[:, view] = cv.warpPerspective(f, matrices[k], (480, 840))
        proc.stdin.write(images.tobytes())
    proc.stdin.close()
    assert proc.wait() == 0


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
