"""Audit the discrete targets from the original public contact and occlusion logs."""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
IDS = dict(zip("ABCDEFGHIJKLMNO", (17, 7, 18, 19, 13, 12, 14, 6, 9, 10, 15, 8, 5, 4, 11)))


def audit(name, start, last):
    logs = {n: [] for n in IDS.values()}
    frames = [start + round((last-start)*j/1176) for j in range(1177)]
    with (ROOT/name/"green_holdUsage.csv").open() as f:
        reader = csv.reader(f)
        assert next(reader)[0] == name
        for limb, a, b, hidden in reader:
            m = re.fullmatch(r"([lr])([hf])\s*(\d+)", limb)
            if not m or int(b) < start or int(m[3]) not in logs:
                continue
            ranges = [(int(x), int(y)) for x, y in re.findall(r"(\d+)-(\d+)", hidden)]
            logs[int(m[3])].append((max(int(a), start), m[2], m[1].upper(), int(b), ranges))
    contacts, spans, gaps = {}, {}, {}
    for key, num in IDS.items():
        hand, feet = "-", ""
        for a, limb, side, b, hidden in sorted(logs[num]):
            if limb == "h":
                if hand != "-":
                    continue
                hand, first_hand = side, a
            else:
                if side in feet:
                    continue
                if not feet:
                    first_foot = a
                feet += side
            seen = [j+75 for j, f in enumerate(frames)
                    if a <= f <= b and not any(x <= f <= y for x,y in hidden)]
            assert seen, (name, key, limb)
            print(name, key, side+limb, "first source use", a, "visible output",
                  seen[0], "to", seen[-1], "total", len(seen))
        contacts[key] = [hand, feet or "-"]
        if hand != "-" and feet and first_hand < first_foot:
            spans[key] = first_foot - first_hand
            gaps[key] = next(i for i,f in enumerate(frames) if f >= first_foot) - next(
                i for i,f in enumerate(frames) if f >= first_hand)
    order = sorted(spans, key=spans.get)
    assert order == sorted(gaps, key=gaps.get)
    assert len(set(spans.values())) == len(set(gaps.values())) == len(order)
    print("Source and resampled intervals", [(k,spans[k],gaps[k]) for k in order])
    return {"contacts": contacts, "transfers": order}


if __name__ == "__main__":
    answer = {"left": audit("p1", 0, 4706), "right": audit("p2a", 300, 1665)}
    assert answer == json.loads((ROOT.parent/"tests"/"gt.json").read_text())
    print("All recorded contacts and rankings verified.")
