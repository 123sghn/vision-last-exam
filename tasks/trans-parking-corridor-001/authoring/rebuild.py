"""Verify the survey against the official 3D tracklets and rebuild the exact optimum."""

from fractions import Fraction as Q
from itertools import combinations, product
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def corners(row):
    _, width, length, x, _, z, yaw = map(float, row[10:17])
    c, s = math.cos(yaw), math.sin(yaw)
    points = []
    for i, j in product((-0.5, 0.5), repeat=2):
        u, v = length * i, width * j
        px = x + c * u + s * v
        pz = z - s * u + c * v
        points.append([round(1000 * px), round(1000 * pz)])
    return points


def widest(left, right):
    # At slope b, the two tight lines have intercepts max_left and min_right.
    # Their difference is piecewise linear. Its extrema occur at one of these
    # slope boundaries or at an endpoint of the allowed interval.
    limit = Q(65, 100)
    slopes = {-limit, limit}
    for group in (left, right):
        for (x, z), (u, v) in combinations(group, 2):
            if z != v:
                b = Q(x - u, z - v)
                if -limit <= b <= limit:
                    slopes.add(b)
    widths = []
    for b in slopes:
        lo = max(x - b * z for x, z in left)
        hi = min(x - b * z for x, z in right)
        widths.append(hi - lo)
    return max(widths)


def rebuild(raw=None):
    spec = json.loads((TASK / "environment/assets/survey.json").read_text())
    identity = json.loads((HERE / "id_map.json").read_text())
    rows = [line.split() for line in (HERE / "boxes.txt").read_text().splitlines()]
    labels = {(int(r[0]), int(r[1])): r for r in rows}
    if raw is not None:
        original = {tuple(line.split()) for line in Path(raw).read_text().splitlines()}
        assert all(tuple(r) in original for r in rows)
    assert len(labels) == len(rows) == 65
    used = set()
    result = {}
    for name, section in spec["sections"].items():
        groups = {}
        for side in ("left", "right"):
            points = {}
            for vehicle in section[side]:
                key = (62 + 2 * section["frame"], identity[vehicle])
                used.add(key)
                row = labels[key]
                car = spec["cars"][vehicle]
                assert (
                    float(row[11]) == car["width"] and float(row[12]) == car["length"]
                )
                points[vehicle] = corners(row)
            groups[side] = points
        cars = sorted([*groups["left"], *groups["right"]])
        limits = {}
        for size in range(4):
            for rem in combinations(cars, size):
                parts = [
                    [pt for k, points in group.items() if k not in rem for pt in points]
                    for group in groups.values()
                ]
                if all(parts):
                    width = widest(*parts)
                    assert width > 0
                    limits[",".join(rem)] = [width.numerator, width.denominator]
        result[name] = {**groups, "widths_mm": limits}
    assert used == set(labels)
    plans = {}
    for moved in combinations(sorted(spec["cars"]), 3):
        widths = []
        for job in result.values():
            key = ",".join(x for x in moved if x in job["left"] or x in job["right"])
            if key not in job["widths_mm"]:
                break
            widths.append(Q(*job["widths_mm"][key]))
        if len(widths) == len(result):
            plans[moved] = min(widths)
    best = max(plans.values())
    viable = {cars: float(w) / 1000 for cars, w in plans.items() if best - w <= 550}
    print("Eligible triples", len(plans), "bottleneck m", float(best) / 1000)
    print("Within the allowance", viable)
    return {"sections": result, "best_mm": [best.numerator, best.denominator]}


if __name__ == "__main__":
    result = rebuild(sys.argv[1] if len(sys.argv) > 1 else None)
    expected = json.loads((TASK / "tests/gt.json").read_text())
    assert expected == result, "The reconstructed 3D survey differs from gt.json"
    print("Verified 65 tracklet rows, 260 corners and the counterfactual limits.")
