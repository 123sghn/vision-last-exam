"""Sensitivity to acquisition time using measured positions, without interpolation."""

import datetime as dt
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
source = Path(sys.argv[1])
days = [113, 115, 117, 125]
sites = json.loads((here / "buoy_keys.json").read_text())
expected = dict(
    reversed(line.split()) for line in (here / "SHA256SUMS").read_text().splitlines()
)
assert hashlib.sha256(source.read_bytes()).hexdigest() == expected["C2020"]


def project(lat, lon):
    """EPSG:3413 in upright pixel units. The constant grid offset cancels."""
    e = 0.08181919084262149

    def t(phi):
        s = e * np.sin(phi)
        return np.tan(np.pi / 4 - phi / 2) * ((1 + s) / (1 - s)) ** (e / 2)

    a = np.deg2rad(70)
    r = 6378137 * np.cos(a) / np.sqrt(1 - (e * np.sin(a)) ** 2)
    bearing = np.deg2rad(lon + 45)
    return (
        r
        * t(np.deg2rad(lat))
        / t(a)
        / 256
        * np.array([np.sin(bearing), np.cos(bearing)])
    )


# One time per date, shared by the stations. The third sample is midnight
# starting the following calendar day. Never fill a missing observation.
records = np.full((4, 3, len(sites), 2), np.nan)
slots = {
    24 * d + h: (i, j) for i, d in enumerate(days) for j, h in enumerate([0, 12, 24])
}
duplicates = []
with source.open() as lines:
    for line in lines:
        year, month, day, hour, key, lat, lon = line.split()[:7]
        if key not in sites:
            continue
        doy = dt.date(int(year), int(month), int(day)).timetuple().tm_yday
        slot = slots.get(24 * doy + int(hour))
        if slot is not None:
            index = (*slot, sites.index(key))
            if np.isfinite(records[index]).all():
                duplicates.append((index, records[index].copy()))
            records[index] = project(float(lat), float(lon))


def center(a):
    return a - a.mean(axis=-2, keepdims=True)


noon = center(records[:, 1])
gt = json.loads((here.parent / "tests/gt.json").read_text())
np.testing.assert_allclose(
    noon[1:] - noon[0], [gt[x][1:] for x in "ABC"], atol=5.1e-7, rtol=0
)
assert np.isfinite(records[[0, 3]]).all()
blind = [
    json.loads((here / "history" / (r + ".json")).read_text())["C"][14]
    for r in ("first", "second")
]

print("Base,C (hours from noon),shift14,error14_first,error14_second")
for i, j in itertools.product(range(3), repeat=2):
    rel = center(records[3, j] - records[0, i])[13]
    dist = np.linalg.norm(rel - np.array([gt["C"][14], *blind]), axis=1)
    print(12 * (i - 1), 12 * (j - 1), *(f"{v:.4f}" for v in dist), sep=",")

keep = np.isfinite(records).all(axis=(0, 1, 3))
print("Sites missing at least one record", (1 + np.flatnonzero(~keep)).tolist())


def compare_grid(grid):
    z = center(grid[:, :, keep])
    target = z[1:, 1] - z[0, 1]
    errors = []
    for ix in itertools.product(range(3), repeat=4):
        pos = z[np.arange(4), ix]
        errors.append(np.linalg.norm(pos[1:] - pos[0] - target, axis=-1))
    errors = np.array(errors)
    rms = np.sqrt(np.mean(errors**2, axis=(1, 2)))
    return float(errors.max()), float(rms.max()), int((rms > 3).sum())


print(
    "Full grid using the last record per slot (maximum, pooled RMS, count above 3 px RMS)"
)
print(compare_grid(records))
# The source contains three duplicate midnights associated with survey A.
# Check all choices, with no change to the C-only table or any noon label.
assert len(duplicates) == 3 and all(i == 1 and j != 1 for (i, j, k), _ in duplicates)
scores = []
for flags in itertools.product([False, True], repeat=len(duplicates)):
    trial = records.copy()
    for flag, (idx, first) in zip(flags, duplicates):
        if flag:
            trial[idx] = first
    scores.append(compare_grid(trial))
print("Across all duplicate choices", np.min(scores, axis=0), np.max(scores, axis=0))
