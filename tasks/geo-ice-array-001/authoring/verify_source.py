import collections
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
import requests

data = Path(sys.argv[1])
t = Path(__file__).resolve().parents[1]
w = t / "environment/assets"


def checked(name):
    return data / name


def p(lat, lon):
    t = np.deg2rad(lat)
    e = 0.08181919084262149

    def f(t):
        return np.tan(np.pi / 4 - t / 2) / (
            (1 - e * np.sin(t)) / (1 + e * np.sin(t))
        ) ** (e / 2)

    t0 = np.deg2rad(70)
    rho = 6378137 * np.cos(t0) / np.sqrt(1 - e * e * np.sin(t0) ** 2) * f(t) / f(t0)
    return (
        np.array([np.sin(np.deg2rad(lon + 45)), np.cos(np.deg2rad(lon + 45))])
        * rho
        / 256
        + 16384
        - 0.5
    )


mo = {
    x.split(";")[0]
    for x in open(checked("ArcticTable_2019.txt"))
    if "mosaic" in x.lower()
}
logs = collections.defaultdict(dict)


def day(d):
    return (dt.date(2020, 1, 1) + dt.timedelta(days=int(d) - 1)).isoformat()


for row in open(checked("C2020")):
    _, m, d, h, k, la, lo = row.split()[:7]
    if k in mo and int(h) == 12:
        j = dt.date(2020, int(m), int(d)).timetuple().tm_yday
        logs[j][k] = p(float(la), float(lo))


def center(d):
    return np.median(list(logs[d].values()), 0).astype(int)


def get(args):
    d, x, y, t, lev = args
    path = checked(f"{d}-{x}-{y}-{t}-{lev}.jpg")
    if path.exists():
        return cv.imread(str(path))
    if "--fetch-tiles" not in sys.argv:
        raise FileNotFoundError(path)
    u = f"https://gibs.earthdata.nasa.gov/wmts/epsg3413/best/MODIS_{t}_CorrectedReflectance_TrueColor/default/{day(d)}/250m/{lev}/{y}/{x}.jpg"
    for i in range(2):
        try:
            r = requests.get(u, timeout=18)
            r.raise_for_status()
            I = cv.imdecode(np.frombuffer(r.content, "u1"), 1)
            if I is not None:
                path.write_bytes(r.content)
                return I
        except Exception as e:
            pass
    print("missing", path, flush=True)
    return np.zeros((512, 512, 3), "u1")


def series(ds):
    keys = sorted(set.intersection(*(set(logs[d]) for d in ds)))
    A = np.array([[logs[d][k] - center(d) + 384 for k in keys] for d in ds])
    good = ((A > 55) & (A < 713)).all((0, 2))
    return A[:, good], np.array(keys)[good]


ds = [108, 113, 115, 117, 125]
a, ids = series(ds)
rng = np.random.default_rng(8952)
order = rng.permutation(len(ids))
a = a[:, order]
ids = ids[order]


def relative(a):
    d = a[1:] - a[0]
    return d - d.mean(axis=1, keepdims=True)


start = np.array([18048, 17088])


def sheet(d):
    x0, y0 = start
    x1 = x0 + 1024
    y1 = y0 + 1024
    work = [
        (d, x, y, "Terra", 5)
        for y in range(y0 // 512, (y1 - 1) // 512 + 1)
        for x in range(x0 // 512, (x1 - 1) // 512 + 1)
    ]
    with cf.ThreadPoolExecutor(4) as pool:
        imgs = dict(zip(work, pool.map(get, work)))
    for im in imgs.values():
        assert im.max() > 0
    grid = np.vstack(
        [
            np.hstack(
                [
                    imgs[d, x, y, "Terra", 5]
                    for x in range(x0 // 512, (x1 - 1) // 512 + 1)
                ]
            )
            for y in range(y0 // 512, (y1 - 1) // 512 + 1)
        ]
    )
    return cv.cvtColor(
        grid[y0 % 512 : y0 % 512 + 1024, x0 % 512 : x0 % 512 + 1024], cv.COLOR_BGR2GRAY
    )


P = a + np.array([center(d) for d in ds])[:, None, :] - 384 - start
B = (P - P[1]).mean(1)
rg = np.random.default_rng(503101)
keys = [str(z) for z in rg.permutation(list("KMW"))]
rot = rg.permutation(4)[:3]

for d, name, r in zip(ds, ["pilot", "base"] + keys, [0, 0] + rot.tolist()):
    im = sheet(d)
    assert np.array_equal(np.rot90(im, r), cv.imread(str(w / (name + ".png")), 0))
for ln in (t / "authoring/SHA256SUMS").read_text().splitlines():
    sha, name = ln.split("  ")
    assert hashlib.sha256((data / name).read_bytes()).hexdigest() == sha, name
log = {
    "base_xy": P[1].round(3).tolist(),
    "pilot_xy": P[0].round(3).tolist(),
    "mean_steps_from_base": B[2:].round(3).tolist(),
}
gt = {
    n: np.vstack(([list("KMW").index(name), k], delta)).round(6).tolist()
    for n, name, k, delta in zip("ABC", keys, rot, relative(P[1:]))
}
for f, x in [
    (w / "station.json", log),
    (t / "tests/gt.json", gt),
    (t / "authoring/buoy_keys.json", ids.tolist()),
]:
    assert x == json.loads(f.read_text())
print("All five maps, ordered buoys, survey log and displacement vectors match.")
