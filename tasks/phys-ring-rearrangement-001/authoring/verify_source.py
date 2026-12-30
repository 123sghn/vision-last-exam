import json
import sys
from pathlib import Path
from subprocess import PIPE, Popen

import cv2
import numpy as np

TASK = Path(__file__).resolve().parents[1]
GROUP = "gamma0_040_Phi_100"


def source(root):
    assembly = root / "assembly" / GROUP
    raw = root / "image_analysis" / ("raw_im_" + GROUP + "_cycle_1-5")

    def matrix(suffix):
        return np.loadtxt(
            assembly / f"{GROUP}_{suffix}.txt",
            max_rows=16,
            skiprows=int(suffix == "frames"),
        )

    times = matrix("frames")
    clock = np.loadtxt(raw / "data_pict.txt", delimiter=",", max_rows=16)
    assert np.array_equal(times[:, 0], np.arange(1, 17))
    assert np.array_equal(times[:, 0], clock[:, 2])
    assert np.all(times[:, 1] == 1) and np.all(clock[:, 3] == 1)
    assert np.allclose(times[:, 2], clock[:, 1], rtol=0, atol=1e-6)
    positions = np.stack([matrix("posx"), matrix("posy")], axis=-1)
    assert positions.shape == (16, 316, 2)
    # A translation fitted to all visible holes maps the authors' cropped
    # coordinates to the video crop. All pair distances are translation invariant.
    positions += [-92, 19]
    return positions


def source_scores(p):
    scores = []
    for i, (x, y) in enumerate(p[0]):
        if 400 <= x <= 3600 and 250 <= y <= 750:
            offsets = p - p[:, i:i+1]
            d = np.linalg.norm(offsets[0], axis=1)
            neighbors = np.argsort(d)[1:7]
            init = offsets[0, neighbors]
            total = 0.0
            for frame in offsets:
                current = frame[neighbors]
                fit = np.linalg.lstsq(init, current, rcond=None)[0]
                total += np.square(current - init @ fit).sum()
            scores.append((float(np.sqrt(total / 96)), i))
    return sorted(scores, reverse=True)


def video(raw):
    args = (
        "ffmpeg -loglevel error -n -f rawvideo -pixel_format bgr24 -video_size 4000x1000 "
        "-framerate 1 -i pipe:0 -filter:v fps=12 -c:v libx264 -crf 16 -preset medium "
        "-threads 3 -g 12 -bf 0 -pix_fmt yuv420p -movflags +faststart -map_metadata -1 "
        "-an rebuilt.mp4"
    )
    with Popen(args.split(), stdin=PIPE) as process:
        for k in range(1, 17):
            image = cv2.imread(str(raw / f"pict_{k:03}.png"))
            process.stdin.write(image[200:1200, 384:4384].tobytes())
        process.stdin.close()
        assert process.wait() == 0


if __name__ == "__main__":
    import hashlib

    folder = Path(sys.argv[1])
    for ln in (TASK / "authoring/SHA256SUMS").read_text().splitlines():
        sha, name = ln.split("  ")
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == sha
    p = source(folder)
    scores = source_scores(p)
    print(len(scores), "candidates. Top two (RMS, zero-based index)", scores[:2])
    best = {"center": p[0, scores[0][1]].tolist()}
    assert best == json.loads((TASK / "tests/gt.json").read_text())
    print("Source hashes, exposure alignment and winning center verified")
    if "--video" in sys.argv:
        video(folder / "image_analysis" / ("raw_im_" + GROUP + "_cycle_1-5"))
