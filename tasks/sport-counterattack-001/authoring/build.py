"""Recreate the two displacement sheets and silent panoramic match clip."""

from pathlib import Path
import hashlib, json, random, string, subprocess, sys
import cv2 as cv
import numpy as np

DIR = Path(__file__).resolve().parent
W, H = 3200, 1080
AA = cv.LINE_AA
INK = (31, 24, 13)
WHITE = (247, 247, 246)
TEAL = (174, 227, 74)
GOLD = (90, 188, 255)


def maps(data):
    rng = random.Random(126031)
    x, y = {}, {}
    for team in ["blue", "white"]:
        ids = sorted(int(k) for k, v in data["players"].items() if v["team"] == team)
        assert len(ids) == 10
        for axis in [x, y]:
            slots = list(range(10))
            rng.shuffle(slots)
            axis.update({n: s + 10 * (team == "white") for n, s in zip(ids, slots)})
    return {n: string.ascii_uppercase[k] for n, k in x.items()}, {
        n: str(k + 1).zfill(2) for n, k in y.items()
    }


def text(im, word, x, y, col=WHITE, scale=0.7, thick=1):
    cv.putText(im, str(word), (x, y), cv.FONT_HERSHEY_DUPLEX, scale, col, thick, AA)


def sheet(data, axis):
    names = maps(data)[axis]
    brand = GOLD if axis else TEAL
    im = np.full((H, W, 3), INK, np.uint8)
    heading = [
        "X   /   ALONG THE PITCH      + RIGHT",
        "Y   /   ACROSS THE PITCH      + TOWARD CAMERA",
    ][axis]
    text(im, heading, 38, 56, brand, 1.27, 2)
    text(
        im,
        "DISPLACEMENT  (m)      /      ONE DOT PER SECOND      /      0 - 20 s",
        1740,
        55,
        WHITE,
        1.05,
        2,
    )
    for k, v in data["players"].items():
        label = names[int(k)]
        idx = int(label) - 1 if axis else ord(label) - 65
        j, i = divmod(idx, 5)
        x = 118 + i * 632
        top = 95 + j * 244
        high = 30 if axis else 50
        y = top + high * 3 + 7
        cv.rectangle(im, (x - 88, top - 4), (x + 529, top + 238), (54, 43, 29), -1)
        col = (255, 186, 99) if j < 2 else WHITE
        text(im, label, x - 80, top + 45, col, 1.36, 2)
        text(im, v["team"].upper(), x - 82, top + 72, col, 0.61, 1)
        for dt in range(0, 21, 5):
            xp = x + 25 * dt
            cv.line(im, (xp, top + 7), (xp, top + 217), (98, 83, 62), 1)
            text(im, dt, xp - 8, top + 235, (204, 197, 181), 0.52)
        for val in range(high - 70, high + 1, 10):
            yp = y - 3 * val
            cv.line(
                im,
                (x, yp),
                (x + 500, yp),
                (126, 136, 142) if val == 0 else (82, 71, 54),
                1 + int(val == 0),
            )
            text(im, val, x + 502, yp + 5, (220, 210, 188), 0.43)
        loc = np.asarray(v["points"])[:, axis]
        pts = [(x + 25 * t, y - round(3 * (p - loc[0]))) for t, p in enumerate(loc)]
        assert len(pts) == 21 and all(top + 7 <= py <= top + 217 for _, py in pts)
        cv.polylines(im, [np.array(pts)], False, brand, 3, AA)
        for p in pts:
            cv.circle(im, p, 4, brand, -1, AA)
    return im


def scene(f):
    a = f[112:720, 96:3296].copy()
    a[:40, :550] = INK
    a[384:, 1488:2416] = INK
    im = np.full((H, W, 3), INK, np.uint8)
    im[236:844] = a
    return im


def frames(src, data):
    for axis in [0, 1]:
        tab = sheet(data, axis)
        for _ in range(75):
            yield tab
    movie = cv.VideoCapture(str(src))
    for j in range(705):
        assert movie.grab()
        if j >= 200:
            ok, f = movie.retrieve()
            assert ok and f.shape == (1080, 4096, 3)
            yield scene(f)
    movie.release()


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[1:])
    data = json.loads((DIR / "record.json").read_text())
    assert hashlib.sha256(src.read_bytes()).hexdigest() == data["demo"]
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{W}x{H}",
        "-r",
        "25",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-preset",
        "medium",
        "-threads",
        "5",
        "-pix_fmt",
        "yuv420p",
        "-an",
        "-map_metadata",
        "-1",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for im in frames(src, data):
        p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
