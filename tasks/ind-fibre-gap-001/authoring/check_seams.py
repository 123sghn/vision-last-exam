"""Compare two competing mosaics to the original unreleased scan margins."""

from pathlib import Path
import sys, json, numpy as np, cv2 as cv

sys.path.insert(0, str(Path("solution").resolve()))
from solve import photos, find, blend, merit

folder = Path(sys.argv[1])
arcs = [find(pic) for pic in photos(Path("environment/assets"))]
order = np.array(json.loads(Path("authoring/selection.json").read_text())["order"])


def joins(grid):
    out = set()
    for d, arr in enumerate((grid, grid.T)):
        for a, b in zip(arr[:-1].ravel(), arr[1:].ravel()):
            if a < 80 and b < 80:
                out.add((int(a + 1), int(b + 1), d))
    return out


def image(label):
    i, j = divmod(int(np.flatnonzero(order == label)[0]), 9)
    return cv.imread(str(folder / f"Snap_{i + 23}_{j + 23}.bmp"), 0)


def compare(face):
    scores = []
    for a, b, d in sorted(face):
        x, y = image(a), image(b)
        if d:
            x, y = x.T, y.T
        mat = cv.matchTemplate(x[:, -205:], y[48:-48, 5:75], cv.TM_CCOEFF_NORMED)
        _, v, _, (i, j) = cv.minMaxLoc(mat)
        scores.append(v)
        print(a, b, d, "correlation", round(v, 4), "step", i + 814, j - 48)
    print("range", min(scores), max(scores))


def alternative(grid, table, detail=True):
    # A move shifts up to two fields, placing the hole at another interior site.
    n = grid.size
    a = grid.ravel()
    k = np.flatnonzero(a == 80)[0]
    l = []
    for i in np.arange(n):
        if i == k or i // 9 in (0, 8) or i % 9 in (0, 8):
            continue
        for j in np.arange(n):
            if j == k:
                continue
            b = a.copy()
            b[i], b[j], b[k] = 80 if i != j else a[i], 80 if i == j else a[i], a[j]
            assert b[i] == 80
            l.append(b)
    b = np.vstack([a] + l).reshape(-1, 9, 9)
    vals = sum(
        table[d, F[:, :-1], F[:, 1:]].sum((1, 2))
        for d, F in enumerate((b, b.transpose(0, 2, 1)))
    )
    ordered = np.argsort(-vals[1:]) + 1
    if detail:
        print("tested", len(l), "score", vals[0])
        for t in ordered[:5]:
            print(
                (np.argwhere(b[t] == 80)[0] + 1).tolist(),
                round(vals[0] - vals[t], 4),
                "changed",
                np.argwhere(b[t] != grid).tolist(),
            )
    return vals[0] - vals[ordered[0]], b[ordered[0]]


best, raw, soft = blend(arcs)
m = soft[3]
q = np.pad(np.clip(m, -9, 8), ((0, 0), (0, 1), (0, 1)), constant_values=-1.0)
loss, bad = alternative(best, q)
for name, x in [
    ("basic", raw[1]),
    ("first search", raw[0]),
    ("weighted", soft[0]),
    ("best", best),
    ("rival", bad),
]:
    print(name, (np.argwhere(x == 80)[0] + 1).tolist(), merit(x, raw[3]), merit(x, m))
print("rival only")
compare(joins(bad) - joins(best))
print("reconstruction only")
compare(joins(best) - joins(bad))
