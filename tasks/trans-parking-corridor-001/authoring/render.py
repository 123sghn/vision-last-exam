"""Offline render from a directory containing KITTI's training/image_02 and image_03 PNGs."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np


def read(root, frame, camera):
    path = root / "training" / f"image_0{camera}" / "0009" / f"{frame:06d}.png"
    image = cv2.imread(str(path))
    if image is None:
        raise FileNotFoundError(path)

    # Soften the plate region in both views without tracking individual vehicles.
    y = np.arange(375)[:, None, None]
    weight = np.clip((y - 204) / 30, 0.0, 1.0)
    fade = np.clip((y - 244) / 54, 0.0, 1.0)
    wide = cv2.GaussianBlur(image, (17, 23), 2.4, sigmaY=3.9)
    small = cv2.GaussianBlur(image, (13, 15), 1.7, sigmaY=2.2)
    soft = wide * fade + small * (1 - fade)
    image = np.rint(image * (1 - weight) + soft * weight).astype("uint8")

    if 140 <= frame <= 182:
        # Advertisement with portraits and a URL.
        times = [
            140,
            144,
            146,
            148,
            150,
            152,
            154,
            156,
            158,
            160,
            162,
            164,
            166,
            168,
            170,
            172,
            174,
            176,
            178,
            180,
            182,
        ]
        edge = [
            1230,
            1110,
            1040,
            985,
            930,
            890,
            860,
            845,
            840,
            850,
            860,
            880,
            900,
            920,
            940,
            960,
            990,
            1040,
            1100,
            1175,
            1210,
        ]
        x = int(np.interp(frame, times, edge)) - (42 if camera == 3 else 0)
        image[:165, x:] = cv2.GaussianBlur(image[:165, x:], (91, 91), 23)
    if 142 <= frame <= 172:
        # Pedestrian behind the right-hand row.
        times = [142, 144, 148, 152, 156, 158, 160, 162, 164, 166, 168, 170, 172]
        center = [1100, 1020, 902, 855, 837, 842, 858, 887, 927, 977, 1056, 1170, 1320]
        x = int(np.interp(frame, times, center))
        a = max(0, x - (55 if camera == 2 else 130))
        b = min(1242, x + 64)
        if b > a:
            image[92:190, a:b] = cv2.GaussianBlur(image[92:190, a:b], (81, 81), 20)
    return image[1:]


def render(root, target):
    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "1242x748",
        "-r",
        "5",
        "-i",
        "-",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "13",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(target),
    ]
    digest = hashlib.sha256()
    sightings = json.loads(Path(__file__).with_name("sightings.json").read_text())
    sheet = np.zeros((748, 1242, 3), np.uint8)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as handle:
        for frame in range(62, 251, 2):
            pair = np.vstack([read(root, frame, camera) for camera in (2, 3)])
            for n, (index, x, y) in enumerate(sightings.values()):
                if 62 + 2 * index == frame:
                    tile = pair[y - 72 : y + 72, x - 88 : x + 88].copy()
                    cv2.circle(tile, (88, 72), 6, (0, 255, 255), 1, cv2.LINE_AA)
                    u, v = 5 + n % 7 * 176, 14 + n // 7 * 144
                    sheet[v : v + 144, u : u + 176] = tile
            digest.update(pair.tobytes())
            handle.stdin.write(pair.tobytes())
        for _ in range(5):
            digest.update(sheet.tobytes())
            handle.stdin.write(sheet.tobytes())
        handle.stdin.close()
        if handle.wait():
            raise RuntimeError("Encoding failed")
    print("Stacked BGR before compression", digest.hexdigest())


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
