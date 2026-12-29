"""Join contact observations to the opening map and reconstruct both histories."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

# Reviewed contact neighborhoods in output pixels. The frame is an approximate
# onset, or a later clear view when the onset is obscured. Coordinates are
# global, with (0,0) at top left. H = grasp, F = shoe. Track the elbow/knee
# back to the shoulder/hip for anatomical side. Repeated contacts are harmless.
OBSERVATIONS = [
    (122, 146, 750, "LH"), (184, 245, 662, "RH"), (223, 325, 543, "RH"),
    (235, 145, 746, "LF"), (260, 260, 731, "LF"), (308, 232, 435, "LH"),
    (322, 246, 661, "RF"), (352, 215, 348, "RH"), (360, 124, 532, "LF"),
    (392, 234, 602, "RF"), (424, 329, 539, "RF"), (438, 133, 292, "LH"),
    (473, 226, 442, "RF"), (494, 70, 447, "LF"), (720, 130, 374, "RF"),
    (770, 183, 140, "RH"), (819, 129, 375, "LF"), (822, 210, 346, "RF"),
    (840, 144, 280, "LF"), (850, 235, 102, "RH"), (908, 301, 257, "RF"),
    (1003, 267, 188, "LF"), (1112, 191, 135, "LF"), (1215, 185, 132, "RF"),
    (75, 738, 657, "LH"), (80, 818, 536, "RH"), (123, 762, 721, "LF"),
    (191, 725, 433, "LH"), (254, 745, 650, "RF"), (291, 702, 350, "RH"),
    (337, 737, 600, "LF"), (408, 820, 534, "RF"), (462, 619, 298, "LH"),
    (525, 625, 533, "LF"), (561, 710, 445, "RF"), (638, 571, 460, "LF"),
    (743, 622, 385, "RF"), (803, 667, 144, "RH"), (837, 620, 385, "LF"),
    (870, 703, 349, "RF"), (920, 718, 102, "RH"), (949, 701, 351, "LF"),
    (993, 784, 252, "RF"), (1128, 747, 184, "LF"), (1206, 746, 186, "RF"),
    (1219, 667, 140, "LF"),
]


def read_map(frame):
    # Fit the visible badge letters. Locate each associated ring by measuring
    # the yellow circumference on either side of that badge.
    b, g, r = cv.split(frame.astype(np.int16))
    mask = ((g - b > 70) & (r - b > 75) & (g > 170)).astype(np.uint8)
    labels = {}
    # Visible alphabet only. Freeze the font raster used when marking the video.
    sheet = cv.imread(str(Path(__file__).with_name("glyphs.png")))
    for key, glyph in zip("ABCDEFGHIJKLMNO", np.hsplit(sheet, 15)):
        score = cv.matchTemplate(frame, glyph, cv.TM_CCOEFF_NORMED)
        for panel, offset in zip(("left", "right"), (0, 492)):
            _, _, _, (u, v) = cv.minMaxLoc(score[:, offset:offset+450])
            x, y = u + offset + 9, v + 9
            candidates = []
            t = np.linspace(0, 2*np.pi, 180)
            for radius in (14, 24, 35):
                for sign in (-1, 1):
                    cx = x + sign*(radius+25)
                    xx = np.rint(cx + radius*np.cos(t)).astype(int)
                    yy = np.rint(y + radius*np.sin(t)).astype(int)
                    if xx.min() >= 0 and xx.max() < frame.shape[1]:
                        candidates.append((mask[yy, xx].mean(), cx))
            strength, cx = max(candidates)
            if strength < .60:
                raise ValueError(f"Could not read map marker {key} in {panel}")
            labels[panel, key] = (cx, y)
    return labels


def solve(workspace):
    cap = cv.VideoCapture(str(workspace/"input.mp4"))
    ok, frame = cap.read()
    assert ok
    centers = read_map(frame)
    timelines = {key: [] for key in centers}
    # Use unoccupied wall crops from opposite ends of the ascent. Check
    # each reviewed witness against the corresponding clear patch. This
    # catches a bad crop or wrong video but cannot identify a limb by itself.
    wanted = {75, 1251} | {t for t, _, _, _ in OBSERVATIONS}
    frames = {}
    for i in range(1, max(wanted)+1):
        if not cap.grab():
            raise ValueError("Incomplete ascent")
        if i in wanted:
            ok, frames[i] = cap.retrieve()
            assert ok
    for t, x, y, limb in sorted(OBSERVATIONS):
        def distance(key):
            u, v = centers[key]
            return (x-u)**2 + (y-v)**2
        target = min(centers, key=distance)
        assert distance(target) < 30**2
        u, v = centers[target]
        patch = np.s_[v-22:v+6, u-13:u+13]
        background = frames[75 if v < 500 else 1251]
        if cv.absdiff(background[patch], frames[t][patch]).mean() < 9:
            raise ValueError(f"Missing contact evidence at {target} in frame {t}")
        timelines[target].append((t, limb))
    result = {}
    for panel in ("left", "right"):
        contacts, intervals = {}, {}
        for (view, key), events in timelines.items():
            if view != panel:
                continue
            hands = [(t, s) for t, (s, k) in events if k == "H"]
            feet = [(t, s) for t, (s, k) in events if k == "F"]
            order = "".join(dict.fromkeys(s for t, s in feet))
            contacts[key] = [hands[0][1] if hands else "-", order or "-"]
            if hands and feet and hands[0][0] < feet[0][0]:
                intervals[key] = feet[0][0] - hands[0][0]
        result[panel] = {"contacts": contacts, "transfers": sorted(intervals, key=intervals.get)}
    (workspace/"answer.json").write_text(json.dumps(result) + "\n")


if __name__ == "__main__":
    solve(Path(sys.argv[1]))
