"""Replay the observed rigid motions of the wall frame.

The opening labels are read from pixels. Turn directions and tool positions
are transcribed from the supplied view. See authoring/README.md for the corresponding frames.
"""
import json
import sys
from pathlib import Path


def rotate(pose, cycle):
    """Each face in cycle goes to the next position. Other faces stay fixed."""
    result = pose.copy()
    for a, b in zip(cycle, cycle[1:] + cycle[:1]):
        result[b] = pose[a]
    return result


# N and S are far from and near the camera. U and D are above and below.
AWAY = "UNDS"       # tilt top away from camera
TOWARD = "USDN"     # tilt top toward camera
CLOCKWISE = "NESW"  # as seen from overhead
COUNTER = "NWSE"


def reconstruct(labels, lid_turn=COUNTER, mallet_turn=CLOCKWISE):
    # At the freeze the tabs for the base point toward the camera.
    start = dict(zip("UEDW", labels))
    start.update(N="lid", S="base")
    fit = rotate(start, AWAY)
    # The base turns away through the vertical position, left/right preserved.
    upright = rotate(rotate(fit, AWAY), AWAY)
    taped = rotate(upright, lid_turn)
    # Watch the black strips as the lid tips toward us.
    assembly = rotate(taped, TOWARD)
    wiped = rotate(assembly, AWAY)
    teardown = rotate(wiped, TOWARD)
    assert assembly["S"] == teardown["S"] == "lid"

    # The base comes up. A second yaw happens between bouts of hammering.
    first = rotate(teardown, TOWARD)
    second = rotate(first, mallet_turn)
    assert first["U"] == second["U"] == "base"
    # The near wall becomes the left jamb. The right wall rises to the top.
    standing = rotate(rotate(second, "SWD"), "EUN")

    def read(pose, positions):
        return "".join(pose[slot] for slot in positions)

    return {
        "tape": read(taped, "WE"),       # first strip left, second right
        "wall": read(assembly, "U"),     # seam at top of vertical lid
        "install": read(assembly, "EW"),
        "remove": read(teardown, "WE"),
        "mallet": read(first, "S") + read(second, "S"),
        "corner": read(standing, "WU"),
    }


def opening_labels(path):
    import cv2 as cv
    import numpy as np

    cap = cv.VideoCapture(str(path))
    ok, frame = cap.read()
    cap.release()
    assert ok
    # Coarse centroids in upper, right, lower, left image order.
    patches = [(405, 51), (596, 238), (378, 390), (240, 206)]
    # OpenCV font rasterization varies across releases. Use the original alphabet.
    sheet = cv.imread(str(Path(__file__).with_name("glyphs.png")), cv.IMREAD_GRAYSCALE)
    letters = []
    for x, y in patches:
        observed = np.min(frame[y-16:y+17, x-16:x+17], axis=-1)
        scores = {}
        for c, template in zip("ABCD", np.hsplit(sheet, 4)):
            scores[c] = cv.matchTemplate(observed, template, cv.TM_CCOEFF_NORMED).item()
        label = max(scores, key=scores.get)
        assert scores[label] > 0.85
        letters.append(label)
    assert len(set(letters)) == 4
    return "".join(letters)


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    answer = reconstruct(opening_labels(workspace / "input.mp4"))
    (workspace / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
