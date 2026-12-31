"""Run from task root with original BMP directory."""

from pathlib import Path
import sys, json
import numpy as np
import cv2 as cv

sys.path.insert(0, str(Path("solution").resolve()))
from solve import find, blend

folder = Path(sys.argv[1])
order = np.array(json.loads(Path("authoring/selection.json").read_text())["order"])
arcs = [
    find(
        cv.resize(
            cv.imread(str(folder / f"Snap_{j}_{k}.bmp"), 0)[144:-144, 144:-144],
            (368, 368),
            interpolation=cv.INTER_AREA,
        )
    )
    for j in range(23, 32)
    for k in range(23, 32)
]
missing = order.argmin()
seq = np.argsort(order)
sites = [9 * i + j for i in range(1, 8) for j in range(1, 8)]

out = []
for h in [missing] + [v for v in sites if v != missing]:
    idx = np.where(seq[1:] == h, missing, seq[1:])
    cs = [arcs[i] for i in idx]

    def metric(a):
        e = a.ravel()
        return int(e[h] == 80), int(np.sum(idx[e[e < 80]] == np.arange(81)[e < 80]))

    best, raw, weighted = blend(cs)
    result = (*metric(best), *metric(weighted[0]), *metric(raw[0]), *metric(raw[1]))
    out.append(result)
    print(h, *result, flush=True)
    if h == missing:
        for kw in (
            {"step": 460},
            {"step": 462},
            {"sd": 1.6},
            {"sd": 2.0},
            {"penalty": 2.5},
            {"penalty": 3.5},
            {"weight": 0.75},
            {"weight": 1.25},
        ):
            print("perturbation", kw, metric(blend(cs, **kw)[0]), flush=True)
print("summary", np.sum(out, axis=0))
