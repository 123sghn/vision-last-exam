"""Count accepted car choices under simple film-free ranking rules."""

from collections import Counter
import json
from pathlib import Path
import runpy

t = Path(__file__).resolve().parents[1]
spec = json.loads((t / "environment/assets/survey.json").read_text())
truth = json.loads((t / "tests/gt.json").read_text())
rank = runpy.run_path(str(t / "tests/evaluate.py"))
q = rank["Q"]
occurrences = Counter(
    k for j in spec["sections"].values() for side in ("left", "right") for k in j[side]
)
for key in ("id", "length", "width", "area", "occurrences", "area_times_occurrences"):

    def value(k):
        row = spec["cars"][k]
        area = row["length"] * row["width"]
        return dict(
            row,
            id=k,
            area=area,
            occurrences=occurrences[k],
            area_times_occurrences=area * occurrences[k],
        )[key]

    for reverse in (True, False):
        moved = sorted(spec["cars"], key=value, reverse=reverse)[:3]
        results = rank["after_moves"](truth, moved)
        qualifies = (
            results is not None and min(results.values()) >= q(*truth["best_mm"]) - 550
        )
        print(key, "highest" if reverse else "lowest", moved, bool(qualifies))
