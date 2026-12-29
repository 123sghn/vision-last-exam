"""Independent review using the published head annotations. No downloads."""
import argparse
import csv
import hashlib
import io
import json
from itertools import combinations, product
from pathlib import Path
from zipfile import ZipFile

import numpy as np


HERE = Path(__file__).resolve().parent
CLIP = HERE.parent / "environment/assets/input.mp4"
LABELS_HASH = "63c8de6423862297069c2daa9f1629f07cd89ec0c0384b57c97dadf2f63bf6f3"
VIDEO_HASH = "b3dc63a1168b012ddb3b9183ccad22f7a6532f829c1f987c90b058aae6d1b47c"
CLIP_HASH = "605f5c755527311aa74529342b59906ba333ac92f75d561031d0165c81c81b02"
NAMES = "CAEDB"  # source track IDs 1 through 5
PAIRS = list(combinations(range(5), 2))
CSV = HERE / "heads.csv"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(archive):
    assert digest(archive) == LABELS_HASH
    lines = ["frame,id,x_cm,y_cm,z_cm,top_x,top_y,front_x,front_y,top_occ,front_occ"]
    with ZipFile(archive) as z:
        name = "3DZeF20Lables/train/ZebraFish-04/gt/gt.txt"
        for row in csv.reader(io.StringIO(z.read(name).decode("ascii"))):
            if 685 <= int(row[0]) <= 870:
                lines.append(",".join(row[:7] + row[12:14] + [row[11], row[18]]))
    return ("\n".join(lines) + "\n").encode("ascii")


def check_video(original):
    """Verify both crops on every moving frame against the upstream MP4."""
    import cv2

    assert digest(original) == VIDEO_HASH
    source, clip = cv2.VideoCapture(str(original)), cv2.VideoCapture(str(CLIP))
    lut = np.clip((np.arange(256) - 154) * 1.46 + 164, 0, 255).astype("uint8")
    for _ in range(687):
        assert source.grab()
    for _ in range(48):
        assert clip.grab()
    errors = []
    for _ in range(180):
        ok, frame = source.read()
        assert ok
        for _ in range(2):
            ok, image = clip.read()
            assert ok
            crops = [(73, frame[438:744, 1722:2282]), (744, frame[168:658, 207:1104])]
            for y, crop in crops:
                resized = cv2.resize(crop, (1088, 594), interpolation=cv2.INTER_CUBIC)
                reference = cv2.LUT(resized, lut)
                errors.append(cv2.absdiff(reference, image[y:y+594, 16:1104]).mean())
    assert not clip.grab()
    print(f"Checked {len(errors)} panels. Max mean absolute channel error {max(errors):.3f}/255")
    assert max(errors) < 5


def deltas(heads):
    return np.stack([heads[:, a] - heads[:, b] for a, b in PAIRS], axis=1)


def edges(difference):
    distances = np.linalg.norm(difference, axis=-1)
    nearest = distances.argmin(axis=0)
    result = []
    for p, (i, j) in enumerate(PAIRS):
        t = nearest[p]
        if distances[t, p] < 4:
            assert difference[t, p, 2] != 0
            if difference[t, p, 2] > 0:
                i, j = j, i
            result.append(NAMES[i] + NAMES[j])
    return sorted(result)


def audit():
    rows = np.loadtxt(CSV, delimiter=",", skiprows=1).reshape(186, 5, 11)
    assert np.all(rows[:, :, 0] == np.arange(685, 871)[:, None])
    assert np.all(rows[:, :, 1] == np.arange(1, 6))
    clip_rows = rows[3:-3]
    corr = np.corrcoef(clip_rows[:, :, 4].ravel(), clip_rows[:, :, 8].ravel())
    print(f"Depth vs. downward front-view y correlation {corr[0, 1]:.4f}")
    data = deltas(rows)
    core = data[3:-3]
    xyz = core[:, :, 2:5]
    gt = edges(xyz)
    assert gt == sorted(json.loads((HERE.parent / "tests/gt.json").read_text()))
    dist = np.linalg.norm(xyz, axis=2)
    top = np.linalg.norm(core[:, :, 5:7], axis=2) / 44
    front = np.linalg.norm(core[:, :, 7:9], axis=2) / 63
    projected = np.hypot(top, core[:, :, 8] / 63)
    print("Pair 3D_cm frame  |dz| top_cm front_cm joint_cm clear_only_cm")
    for p, (i, j) in enumerate(PAIRS):
        pair = "".join(sorted(NAMES[i] + NAMES[j]))
        t = dist[:, p].argmin()
        close = dist[:, p] < dist[t, p] + 0.30
        dz = xyz[t, p, 2]
        if dist[t, p] < 4:
            assert np.all(xyz[close, p, 2] * dz > 0)
        clear = (clip_rows[:, [i, j], 9:] == 0).all(axis=(1, 2))
        print(f"{pair} {dist[t,p]:7.4f} {688+t:4} {abs(dz):6.3f} "
              f"{top[:,p].min():6.2f} {front[:,p].min():7.2f} {projected[:,p].min():7.2f} "
              f"{dist[clear, p].min():8.2f}")

    # A simpler synchronized two-view rule happens to work in this clip.
    paired = np.maximum(top, front)
    for use_first in (False, True):
        predicted = []
        for p, (i, j) in enumerate(PAIRS):
            hits = np.flatnonzero(paired[:, p] < 4)
            if len(hits):
                k = hits[0] if use_first else paired[:, p].argmin()
                if core[k, p, 8] > 0:
                    i, j = j, i
                predicted.append(NAMES[i] + NAMES[j])
        mistakes = len(set(gt) - set(predicted)) + len(set(predicted) - set(gt))
        print("First simultaneous hit" if use_first else "Smallest simultaneous maximum",
              "directed set difference size", mistakes)

    def proxy(horizontal=44, vertical=63, shift=0):
        sep = core[:, :, [5, 6, 8]].copy()
        sep[:, :, 2] = data[3+shift:183+shift, :, 8]
        return sep / [horizontal, horizontal, vertical]

    checks = 0
    for h, v, step in product((40, 44, 48), (57, 63, 69), range(1, 7)):
        for offset in range(step):
            assert edges(proxy(h, v)[offset::step]) == gt
            checks += 1
    print(f"Scale and sampling checks passed: {checks}")
    for delay in range(-3, 4):
        assert edges(proxy(shift=delay)) == gt
    for offset in range(30):
        assert edges(proxy()[offset::30]) == gt
    print("All seven timing offsets and all 30 sparse sampling phases passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, help="Original 3DZeF20Lables.zip")
    parser.add_argument("--raw", type=Path, help="Original ZebraFish-04-raw.mp4")
    args = parser.parse_args()
    assert digest(CLIP) == CLIP_HASH
    if args.labels:
        assert extract(args.labels) == CSV.read_bytes()
    if args.raw:
        check_video(args.raw)
    audit()
