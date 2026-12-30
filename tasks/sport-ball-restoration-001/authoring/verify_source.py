"""Recreate the center labels and reproduce motion and interpolation checks."""

import sys
import hashlib
import json
import runpy
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.interpolate import (
    Akima1DInterpolator,
    CubicSpline,
    PchipInterpolator,
    UnivariateSpline,
)

TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment/assets"
SOURCE = json.loads((TASK / "authoring/source.json").read_text())
REFERENCE = runpy.run_path(str(TASK / "solution/solve.py"))
CLICKS = {
    int(k): v
    for k, v in json.loads((TASK / "solution/visible.json").read_text()).items()
}
FRAMES = [j for a, b in SOURCE["frames_inclusive_one_based"] for j in range(a, b + 1)]
PERIODS = [tuple(FRAMES.index(j) for j in p) for p in SOURCE["source_windows"]]
HIDDEN = {i for _, b, c, _ in PERIODS for i in range(b, c + 1)}
VISIBLE = {i for a, _, _, e in PERIODS for i in range(a, e + 1)} - HIDDEN
NAMES = "ABCDEFG"
assert PERIODS == REFERENCE["WINDOWS"]
assert len(FRAMES) == 402 and len(HIDDEN) == 195 and len(VISIBLE) == 56
assert all(b == a + 4 and c == e - 4 for a, b, c, e in PERIODS)
assert VISIBLE - CLICKS.keys() == {82, 83, 162, 292} and CLICKS.keys() <= VISIBLE


def source_centers(folder):
    tables = folder / "gt/gt.txt"
    for path, kind in [
        (tables, "tracks"),
        (folder / "volley_V03.mp4", "video"),
        (ASSETS / "input.mp4", "clip"),
    ]:
        with path.open("rb") as f:
            assert (
                hashlib.file_digest(f, "sha256").hexdigest() == SOURCE[kind + "_sha256"]
            )
    centers = {}
    for i, k, x, y, w, h, *_ in np.loadtxt(tables, delimiter=","):
        if k not in (17, 22) or i not in FRAMES:
            continue
        j = FRAMES.index(i)
        assert j not in centers
        centers[j] = [x + w / 2, y + h / 2]
        if j in HIDDEN:
            # Verify that even the box extremities are inside the erased band.
            assert 93 <= y and y + h <= 510
    assert VISIBLE | HIDDEN <= centers.keys()
    truth = {
        k: [centers[i] for i in range(b, c + 1)]
        for k, (_, b, c, _) in zip(NAMES, PERIODS)
    }
    assert truth == json.loads((TASK / "tests/gt.json").read_text())
    return truth, {i: centers[i] for i in sorted(VISIBLE)}


def source_clip(folder):
    original = cv.VideoCapture(str(folder / "volley_V03.mp4"))
    frames = []
    for j in range(1, max(FRAMES) + 1):
        ok, im = original.read()
        assert ok
        if j in FRAMES:
            im[:60] = 0
            frames.append(im)
    original.release()
    return frames


def rebuild(frames):
    args = (
        "ffmpeg -hide_banner -loglevel error -n -f rawvideo -vcodec rawvideo "
        "-pix_fmt bgr24 -s 1280x720 -r 30 -i - -an -map_metadata -1 -vcodec libx264 "
        "-threads 2 -crf 15 -pix_fmt yuv420p -g 1 -preset veryfast rebuilt.mp4"
    )
    with subprocess.Popen(args.split(), stdin=subprocess.PIPE) as proc:
        for i, im in enumerate(frames):
            f = im.copy()
            if i in HIDDEN:
                f[93:510] = 0
            proc.stdin.write(f.tobytes())
        proc.stdin.close()
        assert proc.wait() == 0


def witnesses(frames, truth, out):
    def sheet(path, observations, columns, images, mark):
        side = 92
        rows = (len(observations) + columns - 1) // columns
        tiles = np.zeros((rows * side, columns * side, 3), np.uint8)
        for idx, (i, (x, y)) in enumerate(sorted(observations.items())):
            a = int(np.clip(round(x / 32) * 32 - side // 2, 0, 1280 - side))
            b = int(np.clip(round(y / 32) * 32 - side // 2, 0, 720 - side))
            patch = images[i][b : b + side, a : a + side].copy()
            if mark:
                cv.circle(
                    patch,
                    (round(x) - a, round(y) - b),
                    16,
                    (70, 235, 85),
                    1,
                    cv.LINE_AA,
                )
            cv.putText(
                patch,
                str(i),
                (2, 12),
                cv.FONT_HERSHEY_SIMPLEX,
                0.38,
                (0, 0, 0),
                3,
                cv.LINE_AA,
            )
            cv.putText(
                patch,
                str(i),
                (2, 12),
                cv.FONT_HERSHEY_SIMPLEX,
                0.38,
                (255, 255, 255),
                1,
                cv.LINE_AA,
            )
            y0, x0 = divmod(idx, columns)
            tiles[y0 * side : (y0 + 1) * side, x0 * side : (x0 + 1) * side] = patch
        assert cv.imwrite(str(path), tiles, [cv.IMWRITE_JPEG_QUALITY, 94])

    revealed = dict(
        zip(sorted(HIDDEN), [pt for block in truth.values() for pt in block])
    )
    sheet(out / "reveal.jpg", revealed, 15, frames, True)
    cap = cv.VideoCapture(str(ASSETS / "input.mp4"))
    public = {}
    for i in range(len(FRAMES)):
        ok, f = cap.read()
        assert ok
        if i in CLICKS:
            public[i] = f
    cap.release()
    sheet(out / "measured.jpg", CLICKS, 13, public, False)


def errors(pred, truth):
    return {
        k: np.linalg.norm(np.array(y) - truth[k], axis=1) for k, y in zip(NAMES, pred)
    }


def metrics(err):
    return dict(
        inside=int(sum(err <= 32)),
        rmse=float(np.sqrt(np.mean(err**2))),
        max=float(err.max()),
        reward=int(np.mean(err**2) <= 225),
    )


def full_report(pred, truth):
    e = errors(pred, truth)
    return {
        **metrics(np.concatenate(list(e.values()))),
        "per_flight": {k: metrics(arr) for k, arr in e.items()},
        "outside_32": {
            k: (b + np.flatnonzero(e[k] > 32)).tolist()
            for k, (_, b, _, _) in zip(NAMES, PERIODS)
        },
    }


def controls(seen, truth, anchor):
    methods = {
        "linear": lambda x, y, t: np.interp(t, x, y),
        "poly2": lambda x, y, t: np.polyval(np.polyfit(x, y, 2), t),
        "poly3": lambda x, y, t: np.polyval(np.polyfit(x, y, 3), t),
        "cubic": lambda x, y, t: CubicSpline(x, y)(t),
        "cubic-natural": lambda x, y, t: CubicSpline(x, y, bc_type="natural")(t),
        "pchip": lambda x, y, t: PchipInterpolator(x, y)(t),
        "akima": lambda x, y, t: Akima1DInterpolator(x, y)(t),
        "makima": lambda x, y, t: Akima1DInterpolator(x, y, method="makima")(t),
    }
    for s in (0.5, 1, 2, 3, 4, 5, 10, 15, 20, 30, 40, 50, 100):
        methods["smoothing-" + str(s)] = lambda x, y, t, s=s: UnivariateSpline(
            x, y, s=len(x) * s
        )(t)
    # Four per side already exhausts all available frames.
    for count in (2, 3, 4):
        for name, fun in methods.items():
            estimates = []
            n = 0
            for a, b, c, e in PERIODS:
                tr = np.array(
                    [i for i in range(a, b) if i in seen][-count:]
                    + [i for i in range(c + 1, e + 1) if i in seen][:count]
                )
                n += len(tr)
                obs = np.array([seen[j] for j in tr])
                estimates.append(
                    np.column_stack(
                        [fun(tr, obs[:, z], np.arange(b, c + 1)) for z in (0, 1)]
                    )
                )
            distances = errors(estimates, truth)
            pooled = np.concatenate(list(distances.values()))
            free_g = pooled.copy()
            free_g[-len(distances["G"]) :] = 0
            yield dict(
                anchors=anchor,
                per_side=count,
                observed=n,
                method=name,
                **metrics(pooled),
                reward_given_G=metrics(free_g)["reward"],
                **{k + "_max": float(row.max()) for k, row in distances.items()},
            )


def diagnostics(truth, archived):
    M = []
    for i, frame, warp in REFERENCE["get_movie"](ASSETS):
        M.append(warp)
        if i in HIDDEN:
            assert np.max(frame[104:500]) <= 3
    assert len(M) == 402
    estimates = []
    translation = np.array(M)
    translation[:, :2, :2] = np.eye(2)
    variants = [
        ("none", None, [np.eye(3)] * len(M)),
        ("translation", None, translation),
        ("single", None, M),
    ]
    for mode, radius, motion in variants:
        for scenario, obs in (("clicks", CLICKS), ("archived_visible", archived)):
            for shared in (False, True):
                y = REFERENCE["fit"](motion, PERIODS, obs, shared)
                estimates.append(
                    dict(
                        anchors=scenario,
                        correction=mode,
                        radius=radius,
                        share_gravity=shared,
                        **full_report(y, truth),
                    )
                )
    return estimates


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    truth, archived = source_centers(folder)
    if "--video" in sys.argv:
        rebuild(source_clip(folder))
    if "--evidence" in sys.argv:
        dest = Path(sys.argv[sys.argv.index("--evidence") + 1])
        dest.mkdir(exist_ok=True)
        witnesses(source_clip(folder), truth, dest)
    rows = list(controls(CLICKS, truth, "clicks")) + list(
        controls(archived, truth, "archived_visible")
    )
    print(
        json.dumps(
            dict(motion=diagnostics(truth, archived), interpolation=rows), indent=2
        )
    )
