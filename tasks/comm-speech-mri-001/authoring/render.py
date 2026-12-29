"""Render 24 shuffled excerpts. Frame indices are zero-based."""

import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
CROP = (slice(5, 47), slice(15, 67))
FPS = 65040 / 781
WINDOW = 225


def load(folder):
    for line in (HERE / "files.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
    rec = {}
    blocks = []
    for line in (HERE / "anchors.txt").read_text().splitlines():
        k, slide, t, sentence = line.split(" ", 3)
        path = next(folder.glob(f"sub005_2drt_{k}_*_r2_video.mp4"))
        if k not in rec:
            f = cv.VideoCapture(str(path))
            assert abs(f.get(cv.CAP_PROP_FPS) - FPS) < 0.001
            arr = []
            while True:
                ok, im = f.read()
                if not ok:
                    break
                arr.append(im[CROP][:, :, 0].copy())
            f.release()
            rec[k] = np.array(arr)
        start = round(float(t) * FPS) - WINDOW // 2
        if blocks and blocks[-1]["source"] == path.name:
            assert blocks[-1]["start"] + WINDOW <= start
        assert 0 <= start <= len(rec[k]) - WINDOW
        blocks.append(
            dict(
                text=sentence,
                source=path.name,
                slide=int(slide),
                start=start,
                frames=rec[k][start : start + WINDOW],
            )
        )
    labels = list("ABCDEFGHIJKLMNOPQRSTUVWX")
    random.Random(45800731).shuffle(labels)
    assert len(blocks) == len(labels)
    for block, label in zip(blocks, labels):
        block["card"] = label
    return blocks


def render(folder, output):
    blocks = load(folder)
    random.Random(29839129).shuffle(blocks)
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "552x504",
        "-r",
        "50",
        "-i",
        "-",
        "-map_metadata",
        "-1",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-bsf:v",
        "filter_units=remove_types=6",
        str(output),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for n, block in enumerate(blocks):
            canvas = np.full((504, 552, 3), (34, 26, 18), np.uint8)
            cv.putText(
                canvas,
                "MRI",
                (20, 45),
                cv.FONT_HERSHEY_DUPLEX,
                1.0,
                (211, 217, 133),
                2,
                cv.LINE_AA,
            )
            cv.putText(
                canvas,
                f"{n + 1:02d} / 24",
                (398, 42),
                cv.FONT_HERSHEY_DUPLEX,
                0.85,
                (235, 241, 245),
                1,
                cv.LINE_AA,
            )
            for f in block["frames"]:
                canvas[68:488, 16:536] = cv.resize(
                    f, (520, 420), interpolation=cv.INTER_CUBIC
                )[:, :, None]
                proc.stdin.write(canvas.tobytes())
    assert proc.returncode == 0
    print(json.dumps(dict(phrases=[b["card"] for b in blocks]), indent=2))


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
