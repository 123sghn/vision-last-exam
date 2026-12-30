"""Test two motion hypotheses in both directions without tracing a lead."""

import argparse
import json
import runpy
from pathlib import Path

import cv2 as cv
import numpy as np

RADII = (32, 48, 64, 80, 96)
REVIEW = (9, 14, 18)


def find_modes(probes, radius):
    """Take the median of the densest cluster, suppress it, and repeat."""
    votes = probes.reshape(-1, 2)
    modes = []
    for _ in range(2):
        dist = np.linalg.norm(votes[:, None] - votes[None, :], axis=-1)
        cluster = dist[(dist <= radius).sum(1).argmax()] <= radius
        mode = np.rint(np.median(votes[cluster], axis=0)).astype(int)
        modes.append(mode)
        votes = votes[np.linalg.norm(votes - mode, axis=1) > 2 * radius]
    return np.array(modes)


def compare(patch, b, c, centers, modes, margin):
    """At each center in B and both possible endpoints in C, compare modes."""
    margins = np.empty((len(RADII), len(centers), 3))
    for k, radius in enumerate(RADII):
        for j, p in enumerate(centers):
            for h, (src, dst, center, sign) in enumerate(
                [(b, c, p, 1)] + [(c, b, p + u, -1) for u in modes]
            ):
                template = patch(src, center, radius)
                scores = []
                for u in modes:
                    window = patch(dst, center + sign * u, radius + margin)
                    ncc = cv.matchTemplate(window, template, cv.TM_CCOEFF_NORMED)
                    scores.append(float(ncc.max()))
                margins[k, j, h] = scores[0] - scores[1]
    return margins


def predict(root, image):
    util = runpy.run_path(str(root / "solution/solve.py"))
    images, p, shifts = util["load"](root / "environment/assets")
    order = util["bind"](images, p, shifts)[0][1]
    maps = [images[0]] + [np.rot90(images[i + 1], -q).copy() for i, q in order]
    centers = p.copy()
    relative = []
    for k in range(3):
        step = shifts[k + 1] - shifts[k]
        probes = np.array(
            [
                util["displacements"](maps[k], maps[k + 1], centers, step, r)
                for r in RADII
            ]
        )
        if k < 2:
            centers += np.median(probes, axis=0)
            relative.append(centers - p - (centers - p).mean(axis=0))

    modes = find_modes(probes, 7)
    print("B to C shifts in upright pixels", modes.tolist())
    print(
        "Clustering radii giving identical modes",
        [r for r in range(2, 10) if np.array_equal(find_modes(probes, r), modes)],
    )
    results = {}
    for margin in range(3, 11):
        if 2 * margin >= np.abs(modes[0] - modes[1]).max():
            continue
        results[margin] = compare(util["patch"], *maps[2:], centers, modes, margin)
    baseline = results[7]
    table = baseline.mean(axis=0)
    print("Station     B      C0      C1     Mean   Pick")
    picks = (table.mean(axis=1) < 0).astype(int)
    for j in np.array(REVIEW) - 1:
        print(
            f"{j + 1:4d}   ",
            *(f"{v:+.4f}" for v in table[j]),
            f"{table[j].mean():+.4f}",
            int(picks[j]),
        )
    print("Stations with mode 1", (np.flatnonzero(picks) + 1).tolist())
    for name, variants in [
        ("Change half-width", results.items()),
        (
            "Omit scoring radius",
            [(r, np.delete(baseline, k, axis=0)) for k, r in enumerate(RADII)],
        ),
    ]:
        for value, trial in variants:
            changed = (trial.mean(axis=(0, 2)) < 0) != picks
            print(
                name, value, "changed stations", (np.flatnonzero(changed) + 1).tolist()
            )

    targets = np.array(REVIEW) - 1
    for bound in (2, 3):
        flips = np.zeros(len(targets), int)
        for x in range(-bound, bound + 1):
            for y in range(-bound, bound + 1):
                shifted = centers[targets] + [x, y]
                score = compare(util["patch"], *maps[2:], shifted, modes, 7)
                flips += (score.mean(axis=(0, 2)) < 0) != picks[targets]
        print(
            "Flips at",
            REVIEW,
            "for center offsets up to",
            bound,
            flips.tolist(),
            "of",
            (2 * bound + 1) ** 2,
        )
    if image:
        diagnostic(image, maps[2:], centers, modes, picks)
    delta = centers + modes[picks] - p
    relative.append(delta - delta.mean(axis=0))
    return order, np.array(relative), modes[1 - picks] - modes[picks]


def diagnostic(path, maps, centers, modes, picks):
    """Show both hypothesized translations with identical B-frame markers."""
    tiles = []
    origin = np.floor(centers[np.array(REVIEW) - 1].mean(0)).astype(int)
    for h, (im, shift) in enumerate(
        zip([maps[0], maps[1], maps[1]], [np.zeros(2, dtype=int), *modes])
    ):
        x, y = origin + shift
        tile = im[y - 58 : y + 58, x - 53 : x + 53]
        lo, hi = np.percentile(tile, [3, 96])
        view = np.clip((tile - lo) * (235 / (hi - lo)), 0, 235).astype(np.uint8)
        view = cv.cvtColor(
            cv.resize(view, None, fx=4, fy=4, interpolation=cv.INTER_CUBIC),
            cv.COLOR_GRAY2BGR,
        )
        for j in np.array(REVIEW) - 1:
            q = np.rint((centers[j] - origin + [53, 58]) * 4 + 1.5).astype(int)
            color = (60, 240, 255) if not h or picks[j] == h - 1 else (255, 190, 110)
            for ink, width in [((20, 20, 20), 4), (color, 2)]:
                cv.circle(view, q, 8, ink, width, cv.LINE_AA)
                cv.putText(
                    view, str(j + 1), q + [10, -9], 0, 0.62, ink, width, cv.LINE_AA
                )
        tile = cv.copyMakeBorder(
            view, 50, 6, 4, 4, cv.BORDER_CONSTANT, value=(35, 30, 26)
        )
        title = (
            "B    Estimated centers"
            if not h
            else f"C    Shift {h - 1}    ({shift[0]}, {shift[1]})"
        )
        cv.putText(tile, title, (16, 32), 0, 0.75, (245, 245, 245), 2, cv.LINE_AA)
        tiles.append(tile)
    from PIL import Image

    rgb = cv.cvtColor(np.hstack(tiles), cv.COLOR_BGR2RGB)
    Image.fromarray(rgb).quantize(128).save(path, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "task", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--image", type=Path)
    args = parser.parse_args()
    order, predicted, alternative = predict(args.task, args.image)
    # Buoy labels enter only after the motion estimates have been fixed.
    reference = json.loads((args.task / "tests/gt.json").read_text())
    assert [list(z) for z in order] == [reference[k][0] for k in "ABC"]
    truth = np.array([reference[k][1:] for k in "ABC"])
    error = np.linalg.norm(predicted - truth, axis=-1)
    print(f"All 99 RMS {np.sqrt(np.mean(error**2)):.4f} px, max {error.max():.4f} px")
    targets = np.array(REVIEW) - 1
    print("C errors in pixels for", REVIEW, error[-1, targets].round(4))
    # Switch one station at a time and recompute the mean over all 33.
    wrong = predicted[-1] + (1 - 1 / len(alternative)) * alternative
    print(
        "C errors if swapped individually",
        np.linalg.norm(wrong[targets] - truth[-1, targets], axis=1).round(4),
    )


if __name__ == "__main__":
    main()
