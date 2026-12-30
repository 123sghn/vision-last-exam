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


def matches(answer, truth):
    if type(answer) is not dict or answer.keys() != {"axis"}:
        return False
    axis = answer["axis"]
    return (
        type(axis) is list
        and len(axis) == 4
        and all(type(a) is int for a in axis)
        and axis in truth["axes"]
    )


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
