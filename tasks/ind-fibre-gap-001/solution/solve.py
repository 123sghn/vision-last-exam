import sys, json, numpy as np, cv2 as cv
from pathlib import Path


def find(img):
    # From edge gradients vote for centres including those outside the frame
    n = len(img)
    sm = cv.GaussianBlur(img.astype("float32"), (0, 0), 2)
    x = cv.Sobel(sm, cv.CV_32F, 1, 0)
    y = cv.Sobel(sm, cv.CV_32F, 0, 1)
    r = np.hypot(x, y)
    m = (r > 100) & (sm > 80) & (sm < 160)
    h, w = np.nonzero(m)
    g = np.stack([x[m], y[m]], 1) / r[m, None]
    p = np.stack([w, h], 1)
    qp = p[:, None, :] + np.arange(45, 69, 2)[None, :, None] * g[:, None, :]
    S = cv.GaussianBlur(
        np.bincount(
            (np.rint(qp[..., 0] + 80) + (n + 160) * np.rint(qp[..., 1] + 80))
            .astype(int)
            .ravel(),
            minlength=(n + 160) ** 2,
        )
        .reshape(n + 160, -1)
        .astype("float32"),
        (0, 0),
        4,
    )
    peaks = np.argwhere((S == cv.dilate(S, np.ones((33, 33), "uint8"))) & (S > 1.25))
    peaks = sorted(peaks, key=lambda v: -S[v[0], v[1]])
    ans = []
    for v in peaks:
        cen = v[::-1] - 80
        if any(np.linalg.norm(cen - a[:2]) < 64 for a in ans):
            continue
        dy = cen - p
        r = np.linalg.norm(dy, axis=1)
        ok = ((dy * g).sum(1) > r * 0.94) & (r > 43) & (r < 73)
        if sum(ok) < 45:
            continue
        a = p[ok].astype(float)
        init = np.r_[cen, np.median(r[ok])]
        for b in [6, 3, 2]:
            use = abs(np.linalg.norm(a - init[:2], axis=1) - init[2]) < b
            if use.sum() < 40:
                break
            q = a[use]
            for _ in range(3):
                diff = init[:2] - q
                rho = np.linalg.norm(diff, axis=1)
                C = np.c_[diff / rho[:, None], -np.ones(len(q))]
                dc = np.linalg.solve(
                    C.T @ C + np.diag([1, 1, 7]),
                    C.T @ (init[2] - rho) + [0, 0, (56 - init[2]) * 7],
                )
                init += dc
        if use.sum() < 40:
            continue
        ans.append(np.r_[init, use.sum()])
    return np.array(ans)


def photos(p):
    return [cv.imread(str(p / f"field{k:02}.png"), 0) for k in range(1, 81)]


def join(M, stop=-5.0):
    # disallow any merge with an overlapping or over-wide layout, preserve cycles
    labels = np.arange(80)
    locations = np.zeros((80, 2), int)
    edges = []
    for k in np.argsort(M.ravel())[::-1]:
        d, i, j = np.unravel_index(k, M.shape)
        if M[d, i, j] < stop:
            break
        a, b = labels[i], labels[j]
        shift = locations[i] + np.eye(2, dtype=int)[d] - locations[j]
        if a != b:
            q = locations[labels == b] + shift
            f = locations[labels == a]
            if np.max(np.ptp(np.vstack((q, f)), axis=0)) >= 9:
                continue
            if set(map(tuple, q)) & set(map(tuple, f)):
                continue
            locations[labels == b] = q
            labels[labels == b] = a
        elif shift.any():
            continue
        edges.append([int(d), int(i), int(j), round(float(M[d, i, j]), 3)])
    return locations, labels, edges


def consistency(M, k=1, alpha=0.6):
    def step(q):
        # For a proposed edge, ask how strongly one square on each side can
        # support it. Bound each completion by the weaker of two three-edge
        # walks, each excluding a repeated opposite corner.

        b = len(q[0])
        lists = [q[0], q[1], q[0].T, q[1].T]
        r = []
        for i in range(4):
            x, y, z = [lists[(i + j) % 4] for j in (1, 2, 3)]
            v = x[:, :, None] + y[None, :, :]
            v[np.arange(b), :, np.arange(b)] = -1e6
            w = np.max(v, axis=1)
            v = y[:, :, None] + z[None, :, :]
            v[np.arange(b), :, np.arange(b)] = -1e6
            h = np.max(v, axis=1)
            cost = np.minimum(
                (w[:, :, None] + z[None, :, :]).max(1),
                (x[:, :, None] + h[None, :, :]).max(1),
            ).T
            r.append(cost)
        y = np.stack([r[0] + r[2].T, r[1] + r[3].T])
        z = (
            y
            - (
                np.median(y, axis=1, keepdims=True)
                + np.median(y, axis=2, keepdims=True)
            )
            * 0.5
        )
        return z

    out = M
    for _ in range(k):
        norm = np.clip(out, -12, 8)
        out = M + alpha * step(norm)
    return out


def geom(cir, d, offset=(461, 8), scale=1.0, penalty=1.6, width=5.0):
    p, q = offset
    if d:
        q = -q
    a = np.vstack(
        [np.c_[v[:, [d, 1 - d, 2, 3]], np.full(len(v), i)] for i, v in enumerate(cir)]
    )
    x = a[a[:, 0] > 282]
    y = a[a[:, 0] < 102]
    f, g = x[:, 4].astype(int), y[:, 4].astype(int)

    def accum(z):
        return np.bincount(
            (f[:, None] * len(cir) + g).ravel(),
            weights=z.ravel(),
            minlength=len(cir) ** 2,
        ).reshape(len(cir), -1)

    dx = x[:, 0, None] - y[:, 0] - p
    dy = x[:, 1, None] - y[:, 1] - q
    # On short arcs the coordinate perpendicular to the edge is unreliable.
    rx = x[:, 2, None]
    ry = y[:, 2]
    sumr = rx + ry
    sx = scale * np.clip((295.0 - x[:, 3, None]) / 190.0, 0.0, 1.0)
    sy = scale * np.clip((295.0 - y[:, 3]) / 190.0, 0.0, 1.0)
    sig = np.sqrt(width**2 + 10**2 * (sx * sx + sy * sy))
    d2 = (dx / sig) ** 2 + (dy / width) ** 2 + ((rx - ry) / 7.0) ** 2
    prob = np.exp(-0.5 * d2)
    dist = np.hypot(dx, dy)
    # The same arc shortening also increases uncertainty in each collision.
    edge = np.maximum(0.0, sumr - dist - 4.0 - 8.0 * (sx + sy))
    overlap = np.clip(edge / 14.0, 0.0, 1.0) * np.clip(
        (np.sqrt(d2) - 1.5) / 3, 0.0, 1.0
    )
    raw = accum(prob) * 2.0 - accum(overlap) * penalty
    np.fill_diagonal(raw, -1e6)
    delta = (
        raw
        - (
            np.partition(raw, -2, axis=0)[-2, :]
            + np.partition(raw, -2, axis=1)[:, -2, None]
        )
        / 2
    )
    return raw + 0.45 * np.minimum(delta, 6)


from scipy.optimize import linear_sum_assignment


def neighbours():
    g = np.arange(81).reshape(9, 9)
    y = np.pad(g, 1, constant_values=81)
    return np.stack([y[2:, 1:-1], y[1:-1, 2:], y[:-2, 1:-1], y[1:-1, :-2]]).reshape(
        4, 81
    )


def fill(xy, group, M, seed=0):
    # A neutral dummy stands for the lost exposure. Entry 81 is outside or unknown.
    rng = np.random.default_rng(seed)
    n = neighbours()
    table = np.zeros((4, 82, 82))
    table[:2, :80, :80] = np.clip(M, -9, 8)
    table[2:] = table[:2].transpose(0, 2, 1)
    rim = (n == 81).any(0)
    table[:, :80, 80] = -1.0
    table[:, 80, :80] = -1.0
    ids = np.flatnonzero(group == np.bincount(group).argmax())
    q = xy[ids] - xy[ids].min(0)
    layout = np.full(82, 81, int)
    layout[q[:, 0] * 9 + q[:, 1]] = ids

    def scores(f):
        # Entry ij is the total if image j occupied site i, given the current surroundings.
        S = table[[2, 3, 0, 1], :, :][np.arange(4)[:, None], f[n], :].sum(0)[:, :81]
        # Neighbours appear in positive and negative order.
        S[:, 80] -= 1000 * rim
        return S

    def fit(f):
        return scores(f)[np.arange(81), f[:81]].sum() * 0.5

    def improve(f):
        # Take the best move exchanging two pieces. Correct the shared edge for adjacent sites.
        for _ in range(120):
            S = scores(f)[:, f[:81]]
            D = S + S.T - np.diag(S)[None, :] - np.diag(S)[:, None]
            for k in [0, 1]:
                i = np.flatnonzero(n[k] != 81)
                j = n[k, i]
                a = f[i]
                b = f[j]
                W = table[k]
                corr = W[a, b] + W[b, a] - W[a, a] - W[b, b]
                D[i, j] += corr
                D[j, i] += corr
            u, v = divmod(D.argmax(), 81)
            if D[u, v] < 1e-6:
                break
            f[u], f[v] = f[v], f[u]
        return f

    holes = np.where(layout[:81] == 81)[0]
    missing = np.setdiff1d(np.arange(81), ids)
    S = scores(layout)[holes][:, missing]
    best = (-np.inf, None)
    for k in range(5):
        f = layout.copy()
        x, y = linear_sum_assignment(-S + rng.normal(0, k * 0.22, S.shape))
        f[holes[x]] = missing[y]
        f = improve(f)
        score = fit(f)
        if score > best[0]:
            best = score, f[:81].reshape(9, 9)
    return best


def scan_offset(cs, options=range(-16, 17, 2)):
    # At a pitch of 90 microns with 368 pixels per 71.875 microns, one step spans about 461 pixels.
    # Estimate skew by the best mutual continuation scores in both directions.
    scores = []
    for skew in options:
        m = np.stack([geom(cs, i, offset=(461, skew)) for i in (0, 1)])
        score = sum(np.sort(m.max(k))[:, -54:].sum() for k in (1, 2))
        scores.append((score, skew))
    return max(scores)[1]


def ring(
    cir, d, offset=(461, 7.5), sigma=2.5, penalty=3.0, weight=1.0, beta=0.45, spread=0.0
):
    p, q = offset
    if d:
        q = -q
    a = np.vstack(
        [np.c_[v[:, [d, 1 - d, 2, 3]], np.full(len(v), i)] for i, v in enumerate(cir)]
    )
    x = a[a[:, 0] > 240]
    y = a[a[:, 0] < 128]
    f, g = x[:, 4].astype(int), y[:, 4].astype(int)

    def accum(z):
        return np.bincount(
            (f[:, None] * len(cir) + g).ravel(),
            weights=z.ravel(),
            minlength=len(cir) ** 2,
        ).reshape(len(cir), -1)

    dx = x[:, 0, None] - y[:, 0] - p
    dy = x[:, 1, None] - y[:, 1] - q
    rx = x[:, 2, None]
    ry = y[:, 2]
    dist = np.hypot(dx, dy)
    gap = dist - rx - ry
    # Distinct sections prefer near contact. The same section can also straddle a gap.
    continuation = 4.8 - 0.5 * (
        (dx / 12) ** 2 + (dy / sigma) ** 2 + ((rx - ry) / 7.0) ** 2
    )
    short = np.maximum(0.0, 1.0 - np.minimum(x[:, None, 3], y[:, 3]) / 280.0)
    distinct = weight * np.exp(
        -0.5 * ((gap - 4.0) / (10 + short * spread)) ** 2
    ) - penalty * np.clip((-gap - 7.0 - spread * short) / (18.0 + spread * short), 0, 1)
    raw = accum(np.logaddexp(continuation, distinct))
    np.fill_diagonal(raw, -1e6)
    delta = (
        raw
        - (
            np.partition(raw, -2, axis=0)[-2, :]
            + np.partition(raw, -2, axis=1)[:, -2, None]
        )
        / 2
    )
    return raw + beta * np.minimum(delta, 6)


def relax(M, f, tries=3500, seed=123):
    rng = np.random.default_rng(seed)
    F = f.ravel().copy()
    n = neighbours()
    table = np.zeros((4, 82, 82))
    table[:2, :80, :80] = np.clip(M, -9, 8)
    table[2:] = table[:2].transpose(0, 2, 1)
    rim = (n == 81).any(0)
    table[:, :80, 80] = -1.0
    table[:, 80, :80] = -1.0

    # Sum the scores along all edges touching a changed site.
    def quality(q):
        return table[:2][np.arange(2)[:, None], q[None, :81], q[n[:2]]].sum()

    def scores(q, ids):
        S = table[[2, 3, 0, 1], :, :][np.arange(4)[:, None], q[n[:, ids]], :].sum(0)[
            :, :81
        ]
        S[:, 80] -= 1000 * rim[ids]
        return S

    q = np.r_[F, 81]
    val = quality(q)
    allids = np.arange(81)
    dist = np.maximum(
        abs(allids[:, None] // 9 - allids // 9), abs(allids[:, None] % 9 - allids % 9)
    )
    for t in range(tries):
        a = scores(q, allids)[allids, q[:81]]
        a = a / (4 - (n == 81).sum(0))
        m = (rng.random(81) - 0.5) * 4 - a
        c = m.argmax()
        size = rng.integers(7, 26)
        ids = np.argpartition(-m + dist[c] * rng.random() * 0.7, size)[:size]
        v = q.copy()
        v[ids] = 81
        P = scores(v, ids)[:, q[ids]]
        i, j = linear_sum_assignment(-P + rng.normal(size=P.shape) * rng.random())
        v[ids[i]] = q[ids[j]]
        for parity in (0, 1, 0):
            s = ids[ids % 2 == parity]
            i, j = linear_sum_assignment(-scores(v, s)[:, v[s]])
            v[s[i]] = v[s[j]]
        w = quality(v)
        if w > val:
            q = v
            val = w
    return val, q[:81].reshape(9, 9)


def placef(cs, step=461, sd=1.8, penalty=3.0, weight=1.0, spread=0.0):
    skew = scan_offset(cs)
    S = np.stack(
        [
            ring(
                cs,
                i,
                (step, skew),
                sigma=sd,
                penalty=penalty,
                weight=weight,
                spread=spread,
            )
            for i in (0, 1)
        ]
    )
    g = []
    for j in (skew, skew - 1, skew + 1):
        m = np.stack(
            [
                ring(
                    cs,
                    i,
                    (step, j),
                    sigma=sd,
                    penalty=penalty,
                    weight=weight,
                    spread=spread,
                )
                for i in (0, 1)
            ]
        )
        for k, w1 in [(3, 0.5), (4, 0.55), (6, 0.5), (7, 0.4), (5, 0.65)]:
            x, gr, e = join(consistency(m, k, w1), -10)
            g.append(fill(x, gr, S))
    opts = []
    done = set()
    for v, h in sorted(g, key=lambda f: -f[0]):
        if h.tobytes() in done:
            continue
        done.add(h.tobytes())
        opts.append(relax(S, h, 950))
        if len(opts) >= 4:
            break
    return max(opts, key=lambda f: f[0])[1], max(g, key=lambda f: f[0])[1], skew, S


def merit(a, s):
    return sum(
        np.pad(np.clip(s[d], -9, 8), ((0, 1), (0, 1)), constant_values=-1)[
            F[:-1], F[1:]
        ].sum()
        for d, F in enumerate([a, a.T])
    )


def blend(cs, **kw):
    gs = []
    for spread in (0.0, 16.0):
        gs.append(placef(cs, spread=spread, **kw))
    t = gs[1][3]
    mixed = [(merit(j, t), j) for g, h, b, m in gs for j in (g, h)]
    for g, h, b, m in gs[:1]:
        mixed.append(relax(t, g, 1500))
    best = max(mixed, key=lambda z: z[0])[1]
    return best, *gs


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    grid = blend([find(img) for img in photos(folder)])[0]
    (folder / "answer.json").write_text(
        json.dumps(dict(site=(np.argwhere(grid == 80)[0] + 1).tolist()))
    )
