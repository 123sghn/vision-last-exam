"""Check possible shortcuts and stress the first-take calibration separately."""

import json
import re
import sys
from itertools import permutations, product
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment as assign
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from read import costs, references, scans, trace


def paths(clips, groups):
    # Grant the correct source file for each excerpt AND the script order.
    # For four excerpts per file, compare all possible 24 paths.
    permutations4 = np.array(list(permutations(range(4))))
    regions = [
        (0, 42, 0, 52),
        (0, 5, 0, 52),
        (0, 10, 0, 52),
        (0, 15, 0, 52),
        (31, 42, 0, 52),
        (36, 42, 0, 52),
        (0, 42, 44, 52),
        (0, 42, 47, 52),
        (0, 42, 0, 8),
        (0, 12, 12, 32),
        (4, 36, 4, 48),
        (0, 10, 37, 52),
    ]
    stats = []
    for region, k, metric in product(
        regions,
        [1, 3, 6, 12, 20, 40, 80, 225],
        ["euclidean", "cityblock", "correlation", "sqeuclidean"],
    ):
        y, z, x, w = region
        p = clips[:, :k, y:z, x:w].mean(1).reshape(24, -1)
        q = clips[:, -k:, y:z, x:w].mean(1).reshape(24, -1)
        dist = cdist(q, p, metric)
        tally = []
        for ordered in groups:
            # Sort in display order to avoid passing any tie break from the key.
            try_paths = np.sort(ordered)[permutations4]
            cost = dist[try_paths[:, :-1], try_paths[:, 1:]].sum(1)
            candidate = try_paths[cost.argmin()]
            tally.append(sum(candidate == ordered))
        stats.append(tally)
    result = np.array(stats)
    print(
        "Head drift and film joins with known groups and script order,",
        result.shape[0],
        "settings. Best total, best per group, full hits",
        result.sum(1).max(),
        result.max(0),
        int(sum(result.sum(1) == 24)),
    )
    print(
        "Time-mean images only, best position count",
        result.reshape(len(regions), 8, 4, -1)[:, 7].sum(-1).max(),
    )


def diagnose(clips, truth):
    def scores(cost):
        row, col = assign(cost)
        return int((col == truth).sum())

    ref = references()
    obs = trace(clips)
    d = costs(obs, ref)
    print(
        "Calibrated independent nearest predictions, globally paired",
        sum(d.argmin(1) == truth),
        scores(d),
    )
    print("Assigned total", d[np.arange(24), truth].sum())
    other = []
    for i, j in enumerate(truth):
        alt = d.copy()
        alt[i, j] = np.inf
        ri, c = assign(alt)
        other.append((alt[ri, c].sum(), i + 1, np.flatnonzero(c != truth) + 1))
    print("Next assignment and changed excerpt numbers", min(other, key=lambda q: q[0]))
    # Supply a separate first-take feature sequence AND remove time ordering.
    # The 60 ms block mean of the second take itself uses temporal centering.
    stat = np.array(
        [
            [scores(cdist(o, r)) for r in ref.transpose(1, 0, 2)]
            for o in obs.transpose(1, 0, 2)
        ]
    )
    print(
        "Out of 2025 choices of single blocks across takes: best, median and full hits",
        stat.max(),
        float(np.median(stat)),
        sum(stat.ravel() == 24),
    )
    # A true single frame from the second reading, retaining first-take references.
    # Center by the mean across the 24 snapshots. Scan all index pairs.
    pixels = (
        clips[:, :, 6:34, 4:48]
        .reshape(24, 225, 7, 4, 11, 4)
        .mean((3, 5))
        .reshape(24, 225, 77)
    )
    pixels -= pixels.mean(axis=0, keepdims=True)
    static = np.array(
        [
            [scores(cdist(o, r)) for r in ref.transpose(1, 0, 2)]
            for o in pixels.transpose(1, 0, 2)
        ]
    )
    print(
        "10,125 single-frame / reference-block pairs: best, median, full hits",
        static.max(),
        float(np.median(static)),
        sum(static.ravel() == 24),
    )

    def temporal_summary(a):
        return np.stack(
            [a.std(1), np.abs(np.diff(a.astype(float), axis=1)).mean(1)], 1
        ).reshape(24, -1)

    print(
        "Regional motion summary",
        scores(cdist(temporal_summary(obs), temporal_summary(ref))),
    )
    print("Reversed sequence", scores(costs(obs[:, ::-1], ref)))
    rng = np.random.default_rng(125500)
    unordered = [
        scores(costs(np.stack([rng.permutation(x) for x in obs]), ref))
        for j in range(20)
    ]
    print("Twenty temporal shuffles", unordered)
    print(
        "Quarter dropped in turn",
        [
            scores(costs(np.delete(obs, ids, 1), np.delete(ref, ids, 1)))
            for ids in np.array_split(np.arange(45), 4)
        ],
    )
    print("Measured regions only")
    grid = np.arange(77).reshape(7, 11)
    for name, columns in [
        ("front", grid[:, :3]),
        ("tongue", grid[:, 3:7]),
        ("back", grid[:, 7:]),
        ("mouth and tongue", grid[:, :7]),
        ("tongue and back", grid[:, 3:]),
    ]:
        c = columns.ravel()
        print(name, scores(costs(obs[:, :, c], ref[:, :, c])))
    shifts = []
    for delta in [-10, -5, 0, 5, 10]:
        modified = clips[:, np.clip(np.arange(225) + delta, 0, 224)]
        shifts.append(scores(costs(trace(modified), ref)))
    print("Excerpt shift -10, -5, 0, +5, +10 frames", shifts)
    return d


if __name__ == "__main__":
    clips = scans(ROOT / "environment/assets/input.mp4")
    text = (ROOT / "instruction.md").read_text()
    table = {
        card: phrase
        for card, phrase in re.findall(r"^\| ([A-X]) \| (.+) \|$", text, re.M)
    }
    key = json.loads((ROOT / "tests/gt.json").read_text())["phrases"]
    truth = np.array([ord(k) - 65 for k in key])
    words = [table[card] for card in key]
    groups = np.array(
        [
            words.index(line.split(" ", 3)[-1])
            for line in (ROOT / "authoring/anchors.txt").read_text().splitlines()
        ]
    ).reshape(6, 4)
    paths(clips, groups)
    diagnose(clips, truth)
