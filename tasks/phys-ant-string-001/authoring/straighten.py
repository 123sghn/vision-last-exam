"""Local triangle straightening cross-check for this particular recording."""

import numpy as np
import cv2 as cv


def cc(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def simplify(seq, pins, rev=False):
    data = np.vstack([pins, seq])
    r = list(range(len(pins), len(data)))
    if rev:
        r.reverse()
    signs = [0] * len(r)
    i = 1
    while i < len(r) - 1:
        a, b, c = r[i - 1 : i + 2]

        A, B, C = data[[a, b, c]]
        if b < len(pins) and cc(A, B, C) * signs[i] > 0:
            i += 1
            continue
        if a == c:
            r[i : i + 2] = []
            signs[i : i + 2] = []
            i = max(i - 2, 1)
            continue
        use = np.ones(len(pins), bool)
        for m, n in [(A, B), (B, C), (C, A)]:
            use &= (
                np.sign(cc(A, B, C))
                * (
                    (n[0] - m[0]) * (pins[:, 1] - m[1])
                    - (n[1] - m[1]) * (pins[:, 0] - m[0])
                )
                > 1e-7
            )
        ns = np.where(use)[0]
        if len(ns) == 0:
            r.pop(i)
            signs.pop(i)
            i = max(i - 1, 1)
        else:
            start = [a, *ns, c]
            idx = cv.convexHull(
                data[start].astype(np.float32), returnPoints=False
            ).reshape(-1)
            keep = [int(start[k]) for k in idx]
            start = keep.index(a)
            keep = keep[start:] + keep[:start]
            if keep[1] == c:
                keep = [a] + keep[:0:-1]
            assert keep[-1] == c
            r[i : i + 1] = keep[1:-1]
            signs[i : i + 1] = [np.sign(cc(A, B, C))] * (len(keep) - 2)
            i = max(i - 1, 1)
    if rev:
        r.reverse()
    return r[1:-1]
