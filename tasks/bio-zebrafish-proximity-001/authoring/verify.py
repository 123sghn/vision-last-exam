"""Verify the published coordinates, compare approximations and replay the landmarks."""

import argparse
import csv
import hashlib
import io
import json
from itertools import permutations
from pathlib import Path
from zipfile import ZipFile
import runpy

import numpy as np


HERE = Path(__file__).resolve().parent
CLIP = HERE.parent / "environment/assets/input.mp4"
LABELS_HASH = "63c8de6423862297069c2daa9f1629f07cd89ec0c0384b57c97dadf2f63bf6f3"
CLIP_HASH = "7d25af28c0421b7246a37b08921079fd63a6ae73a90d92fa90158f20e5bd0b7b"
NAMES = "BDEAC"  # source track IDs 1 through 5
CSV = HERE / "heads.csv"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(archive):
    assert digest(archive) == LABELS_HASH
    lines = ["frame,id,x_cm,y_cm,z_cm,top_x,top_y,front_x,front_y,top_occ,front_occ"]
    with ZipFile(archive) as z:
        name = "3DZeF20Lables/train/ZebraFish-04/gt/gt.txt"
        for row in csv.reader(io.StringIO(z.read(name).decode("ascii"))):
            if 386 <= int(row[0]) <= 795:
                lines.append(",".join(row[:7] + row[12:14] + [row[11], row[18]]))
    return ("\n".join(lines) + "\n").encode("ascii")


def optimum(distances, width=30):
    # Work backwards. At each start frame a suffix either starts now
    # or waits. Store the minimizer as well as the cost.
    windows = np.lib.stride_tricks.sliding_window_view(distances, width, axis=0)
    cost = np.sqrt((windows**2).mean(axis=-1))
    ranked = []
    for seq in permutations(range(5)):
        later = np.zeros(len(cost) + width)
        choices = []
        for x, y in reversed(list(zip(seq, seq[1:] + seq[:1]))):
            values = cost[:, x, y] + later[width:]
            best = np.minimum.accumulate(values[::-1])[::-1]
            # Earliest start attaining each suffix minimum.
            where = np.where(values == best, np.arange(len(best)), len(best))
            choices.append(np.minimum.accumulate(where[::-1])[::-1])
            later = np.r_[best, np.full(width, np.inf)]
        start = 0
        times = []
        for where in choices[::-1]:
            t = int(where[start])
            times.append(t + 386)
            start = t + width
        ranked.append((float(best[0]), "".join(NAMES[i] for i in seq), times))
    return sorted(ranked)


def report(name, d):
    a, b = optimum(d)[:2]
    print(
        name,
        a[1],
        a[2],
        round(a[0], 5),
        "runner-up",
        b[1],
        round(b[0], 5),
        "gap",
        round(b[0] - a[0], 5),
    )
    return a[1]


def seeds(g, stride):
    ids = list(range(0, 409, stride)) + [409]
    v = g[ids][:, np.argsort(list(NAMES))]
    xy = np.concatenate(
        [
            (v[:, :, 5:7] / 2 - [290, 420]) * 1.75,
            (v[:, :, 7:9] / 2 - [130, 163]) * 1050 / 850,
        ],
        axis=2,
    )
    return dict(zip(ids, (np.rint(xy / 12) * 12).astype(int).tolist()))


def check_source(path):
    import cv2
    from rebuild import panels

    assert (
        digest(path)
        == "b3dc63a1168b012ddb3b9183ccad22f7a6532f829c1f987c90b058aae6d1b47c"
    )
    src, clip = [cv2.VideoCapture(str(p)) for p in (path, CLIP)]
    for _ in range(385):
        assert src.grab()
    for _ in range(36):
        assert clip.grab()
    errors = []
    for _ in range(410):
        ok, f = src.read()
        got, im = clip.read()
        assert ok and got
        for ref, y in zip(panels(f), (62, 718)):
            errors.append(cv2.absdiff(ref, im[y : y + 588, 15:1065]).mean())
    assert not clip.grab()
    print("Worst panel mean absolute channel difference", max(errors))
    assert max(errors) < 4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--flow", action="store_true")
    args = parser.parse_args()
    assert digest(CLIP) == CLIP_HASH
    if args.labels:
        assert extract(args.labels) == CSV.read_bytes()
    if args.raw:
        check_source(args.raw)
    g = np.loadtxt(CSV, delimiter=",", skiprows=1).reshape(410, 5, 11)
    assert np.all(g[:, :, 0] == np.arange(386, 796)[:, None]) and np.all(
        g[:, :, 1] == np.arange(1, 6)
    )
    assert np.isfinite(g).all()
    d = g[:, :, None, :] - g[:, None, :, :]
    real = np.linalg.norm(d[:, :, :, 2:5], axis=-1)
    expected = "".join(json.loads((HERE.parent / "tests/gt.json").read_text()))
    assert report("3D", real) == expected
    top = np.linalg.norm(d[:, :, :, 5:7], axis=-1) / 44
    front = np.linalg.norm(d[:, :, :, 7:9], axis=-1) / 63
    for name, m in [
        ("overhead", top),
        ("front", front),
        ("max", np.maximum(top, front)),
        ("paired", np.hypot(top, d[:, :, :, 8] / 63)),
    ]:
        report(name, m)
    for width in (28, 29, 30, 31, 32):
        a, b = optimum(real, width)[:2]
        print("width", width, a[1], round(b[0] - a[0], 4))
    print("occlusion markers", g[:, :, 9:].sum(axis=(0, 1)))
    if args.flow:
        ref = runpy.run_path(str(HERE.parent / "solution/solve.py"))
        images = ref["frames"](CLIP)
        assert seeds(g, 90) == ref["KEYS"]
        for s in [15, 20, 25, 30, 40, 50, 60, 70, 75, 80, 85, 90, 100, 120, 150]:
            keys = seeds(g, s)
            xy = np.array(list(keys.values())).reshape(len(keys), -1)
            linear = np.stack(
                [np.interp(np.arange(len(g)), list(keys), col) for col in xy.T]
            ).T.reshape(-1, 5, 4)
            outputs = []
            for path in (linear, ref["tracks"](images, keys)):
                seq, total, gap = ref["circuit"](path)
                outputs.append(
                    ("".join(seq), round(float(total), 3), round(float(gap), 3))
                )
            print("stride", s, "linear / flow", outputs)
            if s == 90:
                assert outputs[1][0] == expected


if __name__ == "__main__":
    main()
