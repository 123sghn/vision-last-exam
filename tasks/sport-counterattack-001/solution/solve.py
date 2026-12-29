"""Worked camera reconstruction using the charts and reviewed image marks."""

import csv
import json

import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares, linear_sum_assignment


def pitch():
    # Field X,Y in metres and panoramic u,v below the top matte.
    # Circle, halfway stripe, boxes, corner flags and goalposts.
    points = np.array(
        [
            (0, 0, 1634, 132),
            (0, -34, 1617, 39),
            (0, -9.15, 1625, 96),
            (0, 9.15, 1645, 184),
            (-9.15, 0, 1353, 141),
            (9.15, 0, 1916, 140),
            (-36, -20.16, 880, 110),
            (-36, 20.16, 295, 341),
            (36, -20.16, 2350, 94),
            (-52.5, -34, 736, 106),
            (52.5, -34, 2480, 87),
            (-52.5, -3.66, 425, 216),
            (-52.5, 3.66, 308, 253),
            (52.5, -3.66, 2802, 182),
            (-47, -9.16, 573, 177),
            (-47, 9.16, 313, 270),
            (47, -9.16, 2670, 150),
        ],
        float,
    )

    points[:, 2:] += (320, 236)
    return points


def proj(q, X, Y):
    x, y, h, fx, fy, u, v, t, s = q
    a = X + x
    b = y - Y
    r = np.hypot(a, b)
    phi = np.arctan2(a, b)
    return np.array([u + fx * phi, v + fy * np.arctan2(h, r) + t * phi**2 + s * phi]).T


def fit(p=None):
    if p is None:
        p = pitch()
    # Soft priors of eight metres camera height and similar angular scales.
    q0 = [1.5, 50, 8, 1550, 1680, 1908, 116, 100, -10]

    def residual(q):
        res = proj(q, *p[:, :2].T) - p[:, 2:]
        return np.r_[res.ravel(), (q[2] - 8) * 3, (q[4] - q[3]) / 25]

    return least_squares(residual, q0, loss="soft_l1", f_scale=8).x


def invert(q, u, v):
    x, y, h, fx, fy, dx, dy, t, s = q
    phi = (u - dx) / fx
    r = h / np.tan((v - dy - t * phi**2 - s * phi) / fy)
    return np.stack([r * np.sin(phi) - x, y - r * np.cos(phi)], axis=-1)


HERE = Path(__file__).resolve().parent


def runners(team):
    # Each row is the observed path of a single runner. The official records
    # guided inspection. No tactical-board code is stored in these files.
    lines = list(csv.reader((HERE / f"{team}.csv").read_text().splitlines()))
    return {
        int(t): np.array(
            [
                list(map(float, line[j].split())) if line[j] else [np.nan] * 2
                for line in lines[1:]
            ]
        )
        for j, t in enumerate(lines[0])
    }


def trace(image, axis):
    # Printed row-major labels A–T, 01–20. Read the colored dots at grid lines.
    colors = [(174, 227, 74), (90, 188, 255)]
    curves = []
    for j in range(20):
        r, c = divmod(j, 5)
        top = 95 + 244 * r
        zero = top + 7 + (90 if axis else 150)
        dots = []
        for s in range(21):
            x = 118 + 632 * c + 25 * s
            line = image[top : top + 224, x].astype(float)
            ink = np.linalg.norm(line - colors[axis], axis=1) < 90
            assert ink.any()
            dots.append((zero - top - np.median(np.flatnonzero(ink))) / 3)
        curves.append(dots)
    return np.asarray(curves)


def observations(path):
    file = cv.VideoCapture(str(path / "input.mp4"))
    tracks = [runners(team) for team in ("blue", "white")]
    panels = []
    for k in range(655):
        assert file.grab()
        if k in (0, 75):
            panels.append(trace(file.retrieve()[1], k == 75))
        if k in tracks[0]:
            im = file.retrieve()[1]
            for side, team in enumerate(tracks):
                for x, y in team[k]:
                    if np.isnan(x):
                        continue
                    area = im[
                        int(y) - 62 : int(y) + 5, int(x) - 19 : int(x) + 20
                    ].astype(int)
                    b, g, r = cv.split(area.astype(np.float32))
                    jersey = (
                        (b > r + 35) & (b > g + 18)
                        if side == 0
                        else (b > 155) & (g > 155) & (r > 155)
                    )
                    assert jersey.sum() > 2, (k, side, x, y)
    file.release()
    return tracks, panels


def costs(track, panel, q, axis):
    # Interpolate the one-second traces to observation times, remove an
    # independent unknown translation for each run, compare in field metres.
    frames = sorted(f for f in track if f <= 650)
    pts = np.array([track[f] for f in frames])
    observed = invert(q, *pts.transpose(2, 1, 0))[:, :, axis]
    seconds = (np.array(frames) - 150) / 25
    predicted = np.array([np.interp(seconds, np.arange(21), r) for r in panel])
    return np.nanstd(observed[:, None, :] - predicted[None, :, :], axis=2)


def associate(tracks, panels, q):
    pairs = {}
    x_labels = []
    for side, track in enumerate(tracks):
        indexes = []
        for axis, panel in enumerate(panels):
            obj = costs(track, panel[10 * side : 10 * (side + 1)], q, axis)
            i, j = linear_sum_assignment(obj)
            indexes.append(j + 10 * side)
            print("team, axis, total residual", side, axis, round(obj[i, j].sum(), 3))
        labels = [chr(65 + i) for i in indexes[0]]
        x_labels.append(labels)
        pairs.update({k: f"{j + 1:02d}" for k, j in zip(labels, indexes[1])})
    return pairs, x_labels


def play_order(tracks, labels):
    order = []
    with (HERE / "touches.csv").open() as f:
        for row in csv.DictReader(f):
            frame = int(row["frame"])
            # The white redirection is specified in the question.
            side = int(len(order) == 2)
            # Use the nearest marked view, including for the throw-in.
            sample = min(tracks[side], key=lambda t: abs(t - frame))
            assert abs(sample - frame) <= 7
            feet = tracks[side][sample]
            obj = np.array([int(row["x"]), int(row["y"])])
            distances = np.linalg.norm(feet - obj, axis=1)
            print("release", frame, np.round(np.sort(distances)[:2], 2))
            order.append(labels[side][np.nanargmin(distances)])
    return order


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    tracks, panels = observations(workspace)
    pairs, labels = associate(tracks, panels, fit())
    play = play_order(tracks, labels)
    (workspace / "answer.json").write_text(
        json.dumps(dict(channels=pairs, play=play)) + "\n"
    )
