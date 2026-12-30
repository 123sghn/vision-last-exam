"""Regenerate the solver clip from the original dual-view preview."""

import cv2 as cv, numpy as np
import hashlib, subprocess, sys
from pathlib import Path

START, STOP = 386, 795
LABELS = "BDEAC"
# Manually checked head markers on the opening overhead image.
POINTS = [(436, 483), (198, 427), (224, 263), (331, 473), (340, 229)]


def panels(f):
    # Full preview has front on left and overhead on right.
    top = f[420:756, 1642:2242]
    front = f[163:639, 130:980]
    lut = np.clip((np.arange(256) - 154) * 1.46 + 164, 0, 255).astype("uint8")
    return [
        cv.LUT(cv.resize(a, (1050, 588), interpolation=cv.INTER_CUBIC), lut)
        for a in (top, front)
    ]


def view(f, freeze):
    top, front = panels(f)
    out = np.full((1320, 1080, 3), (35, 28, 19), dtype="uint8")
    gold = (81, 226, 255)
    for im, y, tag, width in [(top, 62, "OVERHEAD", 154), (front, 718, "FRONT", 156)]:
        out[y : y + 588, 15:1065] = im
        cv.putText(out, tag, (22, y - 21), 0, 0.76, (243, 238, 230), 2, cv.LINE_AA)
        cv.line(out, (875, y - 30), (875 + width, y - 30), gold, 2)
        for x in [875, 875 + width]:
            cv.line(out, (x, y - 39), (x, y - 21), gold, 2)
        cv.putText(out, "4 cm", (796, y - 22), 0, 0.68, gold, 2, cv.LINE_AA)
    if freeze:
        cv.putText(out, "START  /  IDENTITIES", (375, 41), 0, 0.72, gold, 2, cv.LINE_AA)
        for (x, y), label, (dx, dy) in zip(
            POINTS, LABELS, [(50, -44), (-56, -43), (-57, -43), (-33, -58), (47, -46)]
        ):
            p = (x + 15, y + 62)
            q = (p[0] + dx, p[1] + dy)
            for color, width in [((24, 24, 24), 5), (gold, 2)]:
                cv.line(out, p, q, color, width, cv.LINE_AA)
            cv.circle(out, p, 4, (12, 15, 18), -1, cv.LINE_AA)
            cv.circle(out, p, 2, gold, -1, cv.LINE_AA)
            cv.circle(out, q, 19, (28, 32, 30), -1, cv.LINE_AA)
            cv.circle(out, q, 19, gold, 2, cv.LINE_AA)
            cv.putText(out, label, (q[0] - 9, q[1] + 9), 0, 0.8, gold, 2, cv.LINE_AA)
    return out


def build(src, dst):
    assert (
        hashlib.sha256(src.read_bytes()).hexdigest()
        == "b3dc63a1168b012ddb3b9183ccad22f7a6532f829c1f987c90b058aae6d1b47c"
    )
    cap = cv.VideoCapture(str(src))
    enc = subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "1080x1320",
            "-r",
            "12",
            "-i",
            "pipe:0",
            "-an",
            "-map_metadata",
            "-1",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(dst),
        ],
        stdin=subprocess.PIPE,
    )
    for _ in range(START - 1):
        assert cap.grab()
    for i in range(START, STOP + 1):
        ok, f = cap.read()
        assert ok
        if i == START:
            frozen = view(f, True).tobytes()
            for _ in range(36):
                enc.stdin.write(frozen)
        enc.stdin.write(view(f, False).tobytes())
    enc.stdin.close()
    assert enc.wait() == 0


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
