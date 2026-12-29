"""Audit the frozen media, the two-view transcription and label dependence."""
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solve import reconstruct


def check():
    media = ROOT / "environment/assets/input.mp4"
    assert sha256(media.read_bytes()).hexdigest() == (
        "dbf2dd275a08fa7a1c75f1cb228631ae0e1c71b9462fa7fff96c9a40cad383c3"
    )
    expected = json.loads((ROOT / "tests/gt.json").read_text())
    # This replay keeps the four walls in cyclic order, independent of the
    # six-axis permutations used by the solution.
    top, right, bottom, left = labels = "CADB"
    # After fitting the base, turn it underneath without exchanging the sides.
    far, east, near, west = bottom, right, top, left
    # Near wall's tab moves to the right during lid fitting.
    far, east, near, west = east, near, west, far
    observed = dict(tape=west + east, wall=far, install=east + west, remove=west + east)
    # Invert the box. Camera 2 shows the hinged wall facing the front.
    far, near = near, far
    first_near = near
    far, east, near, west = west, far, east, near
    observed.update(mallet=first_near + near, corner=near + east)
    assert observed == expected == reconstruct(labels)
    by_labels = {tuple(sorted(reconstruct(p).items())) for p in permutations(labels)}
    assert len(by_labels) == 24
    print("Two-view replay and solution agree. Unique complete replies across relabelings:", len(by_labels))
    for name, options, changed in [
        ("Stationary body during lid fitting", {"lid_turn": ""}, set(expected)),
        ("No turn between mallet bouts", {"mallet_turn": ""}, {"mallet", "corner"}),
    ]:
        trial = reconstruct(labels, **options)
        different = {k for k in expected if trial[k] != expected[k]}
        assert changed == different
        print(name, "changes", ", ".join(sorted(different)))


if __name__ == "__main__":
    check()
