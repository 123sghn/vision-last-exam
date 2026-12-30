import numpy as np, cv2
from scipy.spatial import cKDTree


def aperture(mask):
    air = (~mask.any(0)).astype("uint8")
    n, labels, stats, _ = cv2.connectedComponentsWithStats(air, connectivity=4)
    h, w = air.shape
    holes = [
        i
        for i, (x, y, dx, dy, area) in enumerate(stats)
        if i and 0 < x and 0 < y and x + dx < w and y + dy < h
    ]
    eye = max(holes, key=lambda i: stats[i, 4])
    y, x = np.where(labels == eye)
    return np.column_stack((x, y, np.full_like(y, 49)))


def find_axis(mask, r):
    centers = aperture(mask)
    solid = np.argwhere(mask)[:, ::-1].copy()
    tree = cKDTree(solid)
    clear, _ = tree.query(centers)
    a, b = np.mgrid[-49:50, -49:50]
    slopes = np.column_stack((a.ravel(), b.ravel(), np.full(a.size, 49)))
    slopes = slopes[(slopes[:, :2] ** 2).sum(1) <= 49**2]
    probes = []
    for mid in centers[np.argsort(-clear)]:
        if tree.query(mid)[0] < r:
            break
        x, y, _ = mid
        d = slopes[
            (np.abs(slopes[:, 0]) <= min(x, 296 - x))
            & (np.abs(slopes[:, 1]) <= min(y, 461 - y))
        ]
        d2 = (d * d).sum(1)

        def check(d, d2, pts):
            delta = pts - mid
            dot = d @ delta.T
            clipped = np.clip(dot, -d2[:, None], d2[:, None])
            margin = ((delta * delta).sum(1) - r * r) * d2[:, None] - clipped * (
                2 * dot - clipped
            )
            return margin

        # Each failed path yields a site that rules out every line it blocks.
        for u in range(len(probes), 0, -8):
            if not len(d):
                break
            keep = check(d, d2, np.array(probes[max(u - 8, 0) : u])).min(1) >= 0
            d, d2 = d[keep], d2[keep]
        while len(d):
            # All sites closer than r must fall within r+1 of a sampled point.
            sample = mid + np.linspace(-1, 1, 101)[:, None] * d[0]
            ids = np.unique(
                np.concatenate(tree.query_ball_point(sample, r + 1)).astype(int)
            )
            if len(ids):
                margin = check(d[:1], d2[:1], solid[ids])[0]
                if margin.min() < 0:
                    obstacle = solid[ids[margin.argmin()]]
                    probes.append(obstacle)
                    keep = check(d, d2, obstacle[None])[:, 0] >= 0
                    d, d2 = d[keep], d2[keep]
                    continue
            return [int(x), int(y), int(d[0, 0]), int(d[0, 1])]
    return None


if __name__ == "__main__":
    from pathlib import Path
    import sys, json

    folder = Path(sys.argv[1])
    mask = (
        np.stack([cv2.imread(str(p), 0) for p in sorted(folder.glob("z???.png"))]) >= 32
    )
    # The distance to the midpoint bounds the clearance of every tilt.
    tree = cKDTree(np.argwhere(mask)[:, ::-1])
    upper = int(tree.query(aperture(mask))[0].max())
    for radius in range(upper, -1, -1):
        axis = find_axis(mask, radius)
        if axis is not None:
            (folder / "answer.json").write_text(json.dumps({"axis": axis}) + "\n")
            break
