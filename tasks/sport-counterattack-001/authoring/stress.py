"""Sensitivity to geometry and track readings, and tests of reduced inputs."""

import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import linear_sum_assignment as assign
from scipy.spatial.distance import cdist

home = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(home / "solution"))
from solve import observations, fit, pitch, costs

truth = json.loads((home / "tests/gt.json").read_text())
tracks, panels = observations(home / "environment/assets")
q = fit()


def permutations(ts=tracks, cal=q):
    return np.array(
        [
            [
                assign(costs(team, pan[10 * i : 10 * i + 10], cal, axis))[1]
                for axis, pan in enumerate(panels)
            ]
            for i, team in enumerate(ts)
        ]
    )


def identity_score(p):
    return sum(
        int(truth["channels"][chr(65 + 10 * i + x)]) == 1 + 10 * i + y
        for i, (xs, ys) in enumerate(p)
        for x, y in zip(xs, ys)
    )


p = permutations()
assert identity_score(p) == 20
for side, team in enumerate(tracks):
    for axis, panel in enumerate(panels):
        D = costs(team, panel[10 * side : 10 * side + 10], q, axis)
        i, j = assign(D)
        total = D[i, j].sum()
        gaps = []
        for u, v in zip(i, j):
            alt = D.copy()
            alt[u, v] = np.inf
            gaps.append(alt[assign(alt)].sum() - total)
        print(
            ["Blue", "White"][side],
            "XY"[axis],
            "next cost gap (m)",
            round(min(gaps), 3),
        )
rng = np.random.default_rng(38331)


def rate(group):
    out = np.array(list(group))
    print(
        "unchanged assignments",
        int((out == p).all(axis=(1, 2, 3)).sum()),
        "of",
        len(out),
        "pairing range",
        min(map(identity_score, out)),
        max(map(identity_score, out)),
    )


def subset(items):
    return [{f: team[f] for f in items} for team in tracks]


def noisy(e):
    return [
        {f: z + rng.uniform(-e, e, z.shape) for f, z in team.items()} for team in tracks
    ]


print("Omit each landmark")
rate(permutations(cal=fit(np.delete(pitch(), i, 0))) for i in range(len(pitch())))
samples = [f for f in tracks[0] if f <= 650]
print("Omit each observation")
rate(permutations(subset([f for f in samples if f != t])) for t in samples)
for e in [3, 5, 10]:
    print("Jitter +/-", e, "px")
    rate(permutations(noisy(e)) for _ in range(300))
print("Known identities at the first and last observed dots, all tracks supplied")
print("pairs", identity_score(permutations(subset([150, 649]))))
print("Every pair of fully marked views with identity supplied")
from itertools import combinations

count = [
    identity_score(permutations(subset(z)))
    for z in combinations(
        [f for f in samples if all(np.isfinite(tr[f]).all() for tr in tracks)], 2
    )
]
print("n, min, median, max", len(count), min(count), np.median(count), max(count))

# No match footage. Check correlations in the separate charts.
for order in [0, 1, 2]:
    for ab in [False, True]:
        for sign in [-1, 1]:
            pairs = []
            for s in [0, 10]:
                a, b = [np.diff(t[s : s + 10], n=order, axis=1) for t in panels]
                if ab:
                    a, b = np.abs(a), np.abs(b)
                _, matching = assign(cdist(a, sign * b, "correlation"))
                pairs.append([np.arange(10), matching])
            print("chart correlations", order, ab, sign, identity_score(pairs))
