"""Show five views of each ball action, with zero-based movie frame numbers."""

import csv
from pathlib import Path
import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
taps = [
    tuple(map(int, row))
    for row in list(
        csv.reader((root / "solution/touches.csv").read_text().splitlines())
    )[1:]
]
movie = cv.VideoCapture(str(root / "environment/assets/input.mp4"))
rows = {t: [] for t, _, _ in taps}
for j in range(655):
    assert movie.grab()
    for f, x, y in taps:
        if j - f not in [-6, -3, 0, 3, 5]:
            continue
        im = movie.retrieve()[1]
        strip = np.full((23, 228, 3), 28, np.uint8)
        cv.putText(strip, str(j), (7, 18), 0, 0.60, (248, 248, 248), 1, cv.LINE_AA)
        top = max(236, y - 88)
        rows[f].append(np.vstack([strip, im[top : top + 150, x - 114 : x + 114]]))
assert cv.imwrite(
    str(root / "authoring/contacts.jpg"),
    np.vstack([np.hstack(frames) for frames in rows.values()]),
    [cv.IMWRITE_JPEG_QUALITY, 92],
)
