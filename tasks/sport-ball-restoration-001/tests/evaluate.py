"""Offline evaluation using decimal coordinates. The report never echoes an expected or submitted label."""

import json
from decimal import Decimal, getcontext
import stat
import sys
from pathlib import Path

# Read decimal labels and submissions identically at inclusive boundaries.
getcontext().prec = 96


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid_constant(_):
    raise ValueError("non-standard numeric constant")


def point(p):
    return (
        type(p) is list
        and len(p) == 2
        and all(type(x) in (int, Decimal) and Decimal(x).is_finite() for x in p)
    )


def matches(answer, truth):
    if type(answer) is not dict or answer.keys() != truth.keys():
        return False
    errors = []
    for k, v in truth.items():
        if type(answer[k]) is not list or len(v) != len(answer[k]):
            return False
        for q, p in zip(answer[k], v):
            if not point(q) or not (0 <= q[0] <= 1279 and 0 <= q[1] <= 719):
                return False
            e2 = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2
            errors.append(e2)
    return sum(errors) <= len(errors) * 15**2


def assess(path, truth):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 1048576:
            return 0, "missing, empty or oversized answer"
        with path.open("rb") as src:
            data = src.read(1048577)
        if len(data) > 1048576:
            return 0, "oversized answer"
        answer = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=invalid_constant,
            parse_float=Decimal,
        )
        if matches(answer, truth):
            return 1, "correct"
        return 0, "incorrect answer or structure"
    except (
        OSError,
        ValueError,
        TypeError,
        RecursionError,
        OverflowError,
        IndexError,
        KeyError,
        ArithmeticError,
    ):
        return 0, "missing or malformed answer"


if __name__ == "__main__":
    attempt, reference, score_file, report_file = map(Path, sys.argv[1:])
    expected = json.loads(reference.read_text(encoding="utf-8"), parse_float=Decimal)
    score, reason = assess(attempt, expected)
    report = {"reward": score, "status": reason}
    report_file.write_text(json.dumps(report) + "\n", encoding="utf-8")
    score_file.write_text(str(score) + "\n", encoding="ascii")
