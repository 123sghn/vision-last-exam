"""Reproduce a guided visual analysis. Uses only the submitted movie, not the key,
first-take reference measurements, audio or source files. Chosen after viewing.
"""

import sys
from itertools import combinations
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from read import costs, scans, trace


def prefix(z, offset, length):
    seq = z[:, offset : offset + length].astype(float)
    seq -= seq.mean(1, keepdims=True)
    d = costs(seq, seq)
    groups = np.array(list(combinations(range(24), 4)))
    loss = sum(d[groups[:, a], groups[:, b]] for a, b in combinations(range(4), 2))
    return tuple((groups[loss.argmin()] + 1).tolist())


def repeated(clips):
    z = trace(clips)
    winner = prefix(z, 0, 20)
    print("Closest four opening movements over first 100 frames", winner)
    for offset in (0, 2, 4):
        lengths = [12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 40, 41]
        good = [5 * n for n in lengths if prefix(z, offset, n) == winner]
        print("Start", offset * 5, "same quartet for lengths", good)

    # Among the remaining excerpts find motion consistent with the p, n,
    # and k of "pants look". These are signal proxies for movements.
    f = gaussian_filter1d(clips.astype(np.float32), 1.6, axis=1)
    lip = f[:, :, 17:26, 8:16].min(2).max(2)
    nasal = f[:, :, 8:13, 37:43].mean((2, 3))
    back = f[:, :, 13:19, 31:38].mean((2, 3))
    sequences = []
    for i in range(24):
        if i + 1 in winner:
            continue
        _, j = max(
            (
                lip[i, j]
                - min(nasal[i, j + 10 : j + 38])
                + max(back[i, j + 38 : j + 75]),
                j,
            )
            for j in range(15, 87)
        )
        roi = f[i, j - 10 : j + 76, 6:34, 4:48]
        sequences.append((i + 1, j, roi - roi.mean(0, keepdims=True)))
    best = sorted(
        (float(np.sqrt(np.mean((a[2] - b[2]) ** 2))), a[:2], b[:2])
        for a, b in combinations(sequences, 2)
    )
    print(
        "Closest two pairs after oral alignment (RMS, excerpt and local offset)",
        best[:2],
    )
    return winner, [a[0] for a in best[0][1:]]


def sheets(movie, order):
    # Other slots sorted by display number. No intended sound boundaries.
    starts = [*order, *(j for j in range(1, 25) if j not in order)]
    for i in range(0, 24, 6):
        strips = []
        for number in starts[i : i + 6]:
            pics = []
            for j in (30, 55, 70, 85, 105, 120, 140, 165, 185, 205):
                panel = movie[number - 1, j]
                image = cv.resize(panel, (156, 126), interpolation=cv.INTER_CUBIC)
                label = np.full((24, 156), 22, np.uint8)
                cv.putText(
                    label,
                    f"{number:02}   f{j}",
                    (8, 17),
                    cv.FONT_HERSHEY_DUPLEX,
                    0.50,
                    245,
                    1,
                    cv.LINE_AA,
                )
                pics.append(np.vstack([image, label]))
            strips.append(np.hstack(pics))
        assert cv.imwrite(
            str(ROOT / "authoring" / f"strip-{i // 6 + 1}.jpg"),
            np.vstack(strips),
            [cv.IMWRITE_JPEG_QUALITY, 95],
        )


if __name__ == "__main__":
    movie = scans(ROOT / "environment/assets/input.mp4")
    a, b = repeated(movie)
    # Post-trial check for the pause. No sound, calibration or labels.
    for n in (12, 19):
        roi = movie[n - 1, 75:105, 6:34, 4:48]
        means = roi.reshape(2, 3, 5, 28, 44).mean(axis=2)
        rms = np.sqrt(np.mean(np.diff(means, axis=1) ** 2, axis=(1, 2, 3)))
        print(f"Excerpt {n}, motion in 75-89 and 90-104", rms.round(2))
    if "--sheets" in sys.argv:
        sheets(movie, [*a, *b])
