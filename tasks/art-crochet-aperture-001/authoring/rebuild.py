"""Rebuild from the unmodified public CT2Yarn processed C-chain NRRD."""

import gzip
import hashlib
import json
from scipy import ndimage
import sys
from pathlib import Path

import cv2
import numpy as np

SOURCE_SHA256 = "2a4684d4fe7b69602d914fafbaa9eb862f1216447181e5b19a120261220dbbd9"


def read_blocks(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Unexpected source file")
    sums = np.empty((99, 462, 297), dtype=np.uint32)
    with path.open("rb") as stream:
        fields = {}
        for line in stream:
            if not line.strip():
                break
            if b":" in line and not line.startswith(b"#"):
                key, value = line.decode().split(":", 1)
                fields[key] = value.strip()
        if fields["sizes"] != "1189 1851 398" or fields["type"] != "uint16":
            raise ValueError("Unexpected shape or data type")
        with gzip.GzipFile(fileobj=stream) as buf:
            for plane in sums:
                part = np.frombuffer(buf.read(4 * 1851 * 1189 * 2), "<u2")
                slab = part.reshape(4, 1851, 1189)[:, :1848, :1188]
                plane[:] = slab.reshape(4, 462, 4, 297, 4).sum(axis=(0, 2, 4))
            if len(buf.read()) != 2 * 1851 * 1189 * 2:
                raise ValueError("Unexpected source length")
    return sums


def certify(mask):
    # Independent exhaustive check. No nearest-neighbor library or
    # sample locations along the segment are used in this implementation.
    air = ~mask.any(0)
    labels, _ = ndimage.label(air)
    areas = np.bincount(labels.ravel())
    for edge in (labels[0], labels[-1], labels[:, 0], labels[:, -1]):
        areas[edge] = 0
    areas[0] = 0
    centers = np.argwhere(labels == areas.argmax())[:, ::-1]
    points = np.argwhere(mask)[:, ::-1].astype(np.int64)
    slopes = np.array(
        [
            (u, v, 49)
            for u in range(-49, 50)
            for v in range(-49, 50)
            if u * u + v * v <= 49 * 49
        ],
        dtype=np.int64,
    )
    tested = 0
    best = 0
    axes = []
    # A vertical witness supplies a valid lower bound. Descending
    # midpoint bounds accelerate the search for a stronger witness.
    vertical = ndimage.distance_transform_edt(air)
    low = int(vertical[labels == areas.argmax()].max())
    distances = ndimage.distance_transform_edt(~mask)[49]
    for x, y in sorted(centers, key=lambda a: -distances[a[1], a[0]]):
        half = slopes[
            (np.abs(slopes[:, 0]) <= min(x, 296 - x))
            & (np.abs(slopes[:, 1]) <= min(y, 461 - y))
        ]
        tested += len(half)
        if distances[y, x] < max(best, low):
            continue
        # Any possible winner must clear the current record. Each
        # segment lies within 70 of the midpoint. Sites beyond that
        # plus the midpoint bound cannot be limiting.
        v = points - [x, y, 49]
        vv = np.sum(v * v, axis=1)
        order = np.flatnonzero(vv <= (70 + int(distances[y, x]) + 1) ** 2)
        order = order[np.argsort(vv[order])]
        start = 0
        bound = max(best, low)
        peak = int(distances[y, x])
        for radius in range(peak, bound - 1, -1):
            d = half
            dd = (d * d).sum(1)
            start = 0
            block = 8
            while len(d) and start < len(order):
                ii = order[start : start + block]
                cross = np.abs(d @ v[ii].T)
                norm = dd[:, None]
                # If the foot lies beyond an endpoint, that endpoint
                # supplies the squared distance. Otherwise multiply
                # the line distance test by the squared direction norm.
                ok = np.where(
                    cross > norm,
                    vv[ii] + norm - 2 * cross >= radius * radius,
                    (vv[ii] - radius * radius) * norm >= cross * cross,
                )
                rows = ok.all(1)
                d, dd = d[rows], dd[rows]
                start += block
                block = min(2048, 2 * block)
            if len(d):
                if radius > best:
                    axes = []
                    best = radius
                axes.extend([[int(x), int(y), int(u), int(v)] for u, v, _ in d])
                break
    print("Material points", mask.sum(), "eye area", len(centers), "axes", tested)
    print("Best vertical", low, "best full clearance", best, "accepted", len(axes))
    return sorted(axes)


if __name__ == "__main__":
    task = Path(__file__).resolve().parents[1]
    sums = read_blocks(Path(sys.argv[1]))
    for i, s in enumerate(sums):
        png = task / "environment/assets" / f"z{i:03d}.png"
        assert np.array_equal(cv2.imread(str(png), -1), np.minimum(255, s // 2000))
    exact = certify(sums >= 64000)
    assert exact == sorted(json.loads((task / "tests/gt.json").read_text())["axes"])
    print("Source SHA256, all cross-sections and the complete acceptance set verified")
