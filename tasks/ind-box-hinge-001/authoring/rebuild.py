"""Reproduce the task media from two source videos. No downloads."""
import argparse
import hashlib
import subprocess
from pathlib import Path

import cv2
import numpy as np

# Exclusive source endpoints in seconds, with integer 60 Hz sample stride.
START = 9816
CUTS = [(166, 2), (175, 6), (187, 2), (198, 3), (308, 18),
        (315, 4), (360, 16), (366, 4), (437, 16), (443, 2),
        (447, 6), (450, 2), (454, 6), (460.5, 2)]
MASKS = [(197, 202), (236, 242), (263.5, 269), (394.5, 400), (435, 438)]
HASHES = ["852f661e86e343e9f0d65617382a3468", "0f594fe9cebc2e45f454aa9bc65b7aff"]
HOLD = 66
POINTS = [
    ("C", (405, 51), (416, 145)),
    ("A", (596, 238), (476, 224)),
    ("D", (378, 390), (393, 271)),
    ("B", (240, 206), (330, 196)),
]


def source(folder, camera):
    path = folder / f"03_noglove_cam{camera}_720.mp4"
    with path.open("rb") as file:
        digest = hashlib.md5(usedforsecurity=False)
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    if digest.hexdigest() != HASHES[camera - 1]:
        raise ValueError(f"Source checksum differs for {path.name}")
    stream = cv2.VideoCapture(str(path))
    assert stream.isOpened() and stream.get(cv2.CAP_PROP_FPS) == 60
    return stream


def sample(frame, index):
    crop = frame[300:546, 496:896].copy()
    if any(a * 60 <= index < b * 60 for a, b in MASKS):
        crop[:90] = (22, 20, 18)
    return cv2.resize(crop, (800, 492), interpolation=cv2.INTER_CUBIC)


def label(frame):
    gold, navy = (40, 219, 251), (42, 26, 13)
    font, edge = cv2.FONT_HERSHEY_DUPLEX, cv2.LINE_AA
    for letter, start, end in POINTS:
        for color, width in [(navy, 6), (gold, 3)]:
            cv2.line(frame, start, end, color, width, edge)
        for color, radius in [(navy, 8), (gold, 5)]:
            cv2.circle(frame, end, radius, color, -1, edge)
        for color, radius in [(gold, 28), (navy, 25)]:
            cv2.circle(frame, start, radius, color, -1, edge)
        (w, h), _ = cv2.getTextSize(letter, font, 1.03, 2)
        pos = (start[0] - w // 2, start[1] + h // 2)
        cv2.putText(frame, letter, pos, font, 1.03, (255, 255, 255), 2, edge)
    return frame


def build(folder, out):
    video = source(folder, 1)
    video.set(cv2.CAP_PROP_POS_FRAMES, START)
    process = subprocess.Popen([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-s", "800x492", "-pix_fmt", "bgr24", "-framerate", "30", "-i", "-",
        "-map_metadata", "-1", "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out / "input.mp4")
    ], stdin=subprocess.PIPE)
    begin, count = START, HOLD
    with process.stdin as sink:
        for stop, step in CUTS:
            print(f"Source {begin/60:.2f} s -> frame {count}", flush=True)
            for index in range(begin, int(stop * 60)):
                if (index - begin) % step:
                    assert video.grab()
                    continue
                ok, frame = video.read()
                assert ok
                selected = sample(frame, index)
                if index == START:
                    poster = label(selected.copy()).tobytes()
                    for _ in range(HOLD):
                        sink.write(poster)
                sink.write(selected.tobytes())
                count += 1
            begin = int(stop * 60)
    if process.wait():
        raise RuntimeError("Encoding failed")
    video.release()
    print(f"{count} frames at 30 fps")


# Source seconds on the two independent camera clocks. Use the surrounding
# frames for rapid motions. The times do not imply sub-frame synchronization.
SHEETS = {
    "assembly": [163.6, 164.4, 165.5, 175.0, 176.8, 179.3, 182.5, 183.2,
                 185.3, 190.5, 194.1, 196.8, 215.6, 280.6],
    "teardown": [364.2, 370.5, 403.0, 430.0, 438.5, 438.95, 441.2, 444.6,
                 448.7, 449.0, 449.4, 451.6, 455.8, 457.2, 457.5, 457.9],
}


def evidence(folder, out):
    streams = [source(folder, i) for i in (1, 2)]
    for name, times in SHEETS.items():
        rows = []
        for t in times:
            pair = []
            for camera, video in enumerate(streams, 1):
                k = round(t * 60)
                video.set(cv2.CAP_PROP_POS_FRAMES, k)
                ok, frame = video.read()
                if not ok:
                    raise RuntimeError(f"Cannot read frame {k}")
                if camera == 1:
                    crop = frame[300:510, 500:860]
                else:
                    crop = frame[390:600, 496:856]
                tile = cv2.copyMakeBorder(crop, 26, 0, 0, 0, cv2.BORDER_CONSTANT,
                                          value=(34, 31, 27))
                cv2.putText(tile, f"Camera {camera}    {t:.2f} s     #{k}",
                            (10, 18), cv2.FONT_HERSHEY_DUPLEX, .49,
                            (251, 235, 201), 1, cv2.LINE_AA)
                pair.append(tile)
            rows.append(np.hstack(pair))
        ok = cv2.imwrite(str(out / f"{name}.jpg"), np.vstack(rows),
                         [cv2.IMWRITE_JPEG_QUALITY, 90])
        if not ok:
            raise RuntimeError("Cannot save evidence")
    for stream in streams:
        stream.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(exist_ok=True, parents=True)
    evidence(args.source_dir, args.output_dir)
    build(args.source_dir, args.output_dir)
