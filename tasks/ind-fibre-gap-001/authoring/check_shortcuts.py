"""Hold the 9x9 placement algorithm fixed and change only its input evidence.
Run from the task root. The last comparison opens the original stage-derived layout.
"""

from pathlib import Path
import numpy as np
import json, sys

sys.path.insert(0, str(Path("solution").resolve()))
from solve import join, fill, consistency, photos, relax, blend, find, scan_offset, ring

folder = Path("environment/assets")
imgs = photos(folder)
cir = [find(im) for im in imgs]
skew = scan_offset(cir)


def strip(axis, width, kind):
    # Column x increases first. Give strip baselines the measured transverse drift.
    arr = np.array(imgs, dtype=float)
    if axis:
        arr = arr.transpose(0, 2, 1)
    if kind == "mask":
        arr = (arr > 130).astype(float)
    if kind == "gradient":
        arr = np.gradient(arr, axis=1)
    a, b = arr[:, :, -width:].mean(2), arr[:, :, :width].mean(2)
    q = round(skew) * (-1 if axis else 1)
    a = np.roll(a, -q, axis=1)[:, 20:-20]
    b = b[:, 20:-20]

    def normalize(f):
        f = f - f.mean(1, keepdims=True)
        return f / np.maximum(1e-8, np.linalg.norm(f, axis=1, keepdims=True))

    table = normalize(a) @ normalize(b).T
    table = 2 * (table - np.median(table)) / max(0.01, table.std())
    np.fill_diagonal(table, -1e6)
    return table


def search(M):
    poses = []
    for k, v in [(3, 0.5), (4, 0.55), (6, 0.5), (7, 0.4), (5, 0.65)]:
        x, g, _ = join(consistency(M, k, v), -10)
        poses.append(fill(x, g, M))
    trials = [relax(M, h, 950) for _, h in sorted(poses, key=lambda z: -z[0])[:4]]
    return max(trials + poses, key=lambda z: z[0])[1]


runs = []
for kind in ["grey", "mask", "gradient"]:
    for w in [1, 4, 12, 30]:
        m = np.stack([strip(d, w, kind) for d in [0, 1]])
        runs.append((kind, w, search(m)))
for penalty, weight in [(0, 0), (0, 1), (3, 0), (3, 1)]:
    M = np.stack(
        [
            ring(
                cir,
                d,
                (461, skew),
                sigma=1.8,
                penalty=penalty,
                weight=weight,
                spread=16,
            )
            for d in [0, 1]
        ]
    )
    runs.append(("arcs", (penalty, weight), search(M)))
for seed in range(6):
    f = np.random.default_rng(seed).permutation(80)
    h = blend([cir[i] for i in f])[0]
    runs.append(("renamed", seed, np.r_[f, 80][h]))
expected = (
    np.array(json.loads(Path("authoring/selection.json").read_text())["order"]).reshape(
        9, 9
    )
    - 1
) % 81
print("method,setting,prediction,correct vacancy,correct fields")
for k, v, grid in runs:
    pos = np.argwhere(grid == 80)[0]
    print(
        k,
        v,
        tuple(int(x + 1) for x in pos),
        int(expected[tuple(pos)] == 80),
        int(((grid == expected) & (grid < 80)).sum()),
    )
