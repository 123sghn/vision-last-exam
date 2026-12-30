"""Grade one global decision and its bottleneck, without floating-point threshold drift."""

from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from pathlib import Path
import stat
import sys

Q = Fraction
LIMIT = 8192


def unique(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate JSON key")
    return value


def reject(_):
    raise ValueError("nonfinite number")


def number(s):
    x = Decimal(s)
    if not x.is_finite() or x.copy_abs() > 100:
        raise ValueError("out of range")
    if x == 0:
        return Q(0)
    if x.copy_abs() < Decimal("1e-12"):
        raise ValueError("out of range")
    return Q(x)


def after_moves(truth, moved):
    if (
        type(moved) is not list
        or len(moved) != 3
        or any(type(k) is not str for k in moved)
    ):
        return None
    keys = set(moved)
    if len(keys) != 3:
        return None
    used = set()
    current = {}
    for name, section in truth["sections"].items():
        local = keys.intersection(section["left"].keys() | section["right"].keys())
        used.update(local)
        limit = section["widths_mm"].get(",".join(sorted(local)))
        if limit is None:
            return None
        current[name] = Q(*limit)
    return current if used == keys else None


def check(path, truth):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= LIMIT:
            return 0
        with path.open("rb") as f:
            raw = f.read(LIMIT + 1)
        if len(raw) > LIMIT:
            return 0
        answer = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
            parse_float=number,
            parse_int=number,
        )
        if type(answer) is not dict or set(answer) != {"move", "width"}:
            return 0
        jobs = after_moves(truth, answer["move"])
        width = answer["width"]
        if jobs is None or type(width) is not Q or width <= 0:
            return 0
        minimum = min(jobs.values())
        return int(
            minimum >= Q(*truth["best_mm"]) - 550
            and abs(1000 * width - minimum) <= 550
        )
    except (
        OSError,
        ValueError,
        TypeError,
        RecursionError,
        OverflowError,
        InvalidOperation,
    ):
        return 0


if __name__ == "__main__":
    attempt, reference, score_file, report_file = map(Path, sys.argv[1:])
    reward = check(attempt, json.loads(reference.read_text(encoding="utf-8")))
    report_file.write_text(json.dumps({"reward": reward}) + "\n", encoding="utf-8")
    score_file.write_text(str(reward) + "\n", encoding="ascii")
