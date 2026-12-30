"""Verify all contact sheet sightings against the submitted video and tracklets."""

import json
from pathlib import Path
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def identify():
    capture = cv2.VideoCapture(str(TASK / "environment/assets/street.mp4"))
    images = []
    while True:
        ok, img = capture.read()
        if not ok:
            break
        images.append(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    capture.release()
    assert len(images) == 100
    upper = [im[:374, :] for im in images[:95]]
    sheet = images[95]
    matches = {}
    scores = []
    for n in range(35):
        u, v = 5 + n % 7 * 176, 14 + n // 7 * 144
        tile = sheet[v : v + 144, u : u + 176]
        # Exclude the small mark by using the top half only for search.
        target = tile[3:61, 3:173]
        candidates = []
        for i, img in enumerate(upper):
            _, score, _, (x, y) = cv2.minMaxLoc(
                cv2.matchTemplate(img, target, cv2.TM_CCOEFF_NORMED)
            )
            candidates.append((score, i, x + 85, y + 69))
        candidates.sort(reverse=True)
        score, frame, x, y = candidates[0]
        matches[f"P{n + 1:02}"] = [frame, x, y]
        scores.append([score, score - candidates[1][0]])
    print(
        "Lowest matched correlation and narrowest margin over another frame",
        np.min(scores, axis=0),
    )
    return matches


def confirm(points, rows):
    identity = json.loads((HERE / "id_map.json").read_text())
    for name, (frame, u, v) in points.items():
        # The official vertical coordinates precede the one-row crop.
        containing = [
            r
            for r in rows
            if int(r[0]) == 62 + 2 * frame
            and r[2] != "DontCare"
            and float(r[6]) <= u <= float(r[8])
            and float(r[7]) <= v + 1 <= float(r[9])
        ]
        nearest = min(containing, key=lambda r: float(r[15]))
        assert int(nearest[1]) == identity[name], name
    print(
        "All 35 target rectangles contain their mark. No nearer labeled vehicle covers a mark."
    )


if __name__ == "__main__":
    cv2.setNumThreads(1)
    recovered = identify()
    truth = json.loads((HERE / "sightings.json").read_text())
    assert recovered == truth, [
        (k, recovered[k], truth[k]) for k in recovered if recovered[k] != truth[k]
    ]
    print("All 35 frame numbers and marked coordinates recovered exactly.")
    if len(sys.argv) > 1:
        confirm(
            recovered, [r.split() for r in Path(sys.argv[1]).read_text().splitlines()]
        )
