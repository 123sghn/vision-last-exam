"""Build low-resolution, independent first-take references, in card order only."""

import hashlib
import random
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from render import CROP, FPS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "solution"))
from read import trace


def build(folder):
    refs = {}
    labels = list("ABCDEFGHIJKLMNOPQRSTUVWX")
    random.Random(45800731).shuffle(labels)
    for label, line in zip(
        labels, (HERE / "calibration.txt").read_text().splitlines(), strict=True
    ):
        k, t = line.split()
        f = next(folder.glob(f"sub005_2drt_{k}_*_r1_video.mp4"))
        assert (
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}"
            in (HERE / "files.sha256").read_text().splitlines()
        )
        cap = cv.VideoCapture(str(f))
        start = round(float(t) * FPS) - 112
        cap.set(cv.CAP_PROP_POS_FRAMES, start)
        refs[label] = np.array(
            [cap.read()[1][CROP][:, :, 0].copy() for _ in range(225)]
        )
        cap.release()
    return np.stack([refs[k] for k in sorted(refs)])


if __name__ == "__main__":
    a = trace(build(Path(sys.argv[1])))
    np.savetxt(sys.argv[2], a.reshape(-1, a.shape[-1]), fmt="%d", delimiter=",")
