"""Hybrid reference. Read the visual landmarks, measure stereo parallax and solve the three-permit problem."""

import json
from pathlib import Path
import sys
import cv2
import numpy as np
from itertools import combinations

HERE = Path(__file__).resolve().parent
F, U, V = 721.5377, 609.5593, 171.854
K = np.array([[F, 0, U], [0, F, V], [0, 0, 1.0]])
FB = 44.85728 + 339.52420


def decode(path):
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, image = cap.read()
        if not ok:
            break
        frames.append(
            tuple(
                cv2.cvtColor(view, cv2.COLOR_BGR2GRAY) for view in np.vsplit(image, 2)
            )
        )
    cap.release()
    if len(frames) != 100:
        raise RuntimeError("Incomplete stereo drive")
    return frames[:95]


def flow(a, b, points, temporal=False):
    win, level = (25, 4) if temporal else (21, 3)
    q, s, _ = cv2.calcOpticalFlowPyrLK(
        a, b, points, None, winSize=(win, win), maxLevel=level
    )
    p, t, _ = cv2.calcOpticalFlowPyrLK(
        b, a, q, None, winSize=(win, win), maxLevel=level
    )
    passed = (s[:, 0] > 0) & (t[:, 0] > 0)
    return q, passed & (
        np.linalg.norm(p - points, axis=1) < (0.5 if temporal else 0.35)
    )


def step(current, following):
    left, right = current
    p = cv2.goodFeaturesToTrack(left, 2200, 0.0008, 5, blockSize=5).reshape(-1, 2)
    q, valid = flow(left, right, p)
    disparity = p[:, 0] - q[:, 0]
    valid &= (np.abs(p[:, 1] - q[:, 1]) < 1.1) & (disparity >= 5) & (disparity <= 115)
    p, z = p[valid], FB / disparity[valid]
    points = np.c_[(p[:, 0] - U) / F, (p[:, 1] - V) / F, np.ones(len(z))] * z[:, None]
    tracked, valid = flow(left, following[0], p, temporal=True)
    ok, rot, offset, _ = cv2.solvePnPRansac(
        points[valid],
        tracked[valid],
        K,
        None,
        iterationsCount=300,
        reprojectionError=1.5,
        flags=cv2.SOLVEPNP_ITERATIVE,
    )
    if not ok:
        raise RuntimeError("Could not register the road")
    mat = np.eye(4)
    mat[:3, :3] = cv2.Rodrigues(rot)[0]
    mat[:3, 3] = offset.ravel()
    return mat


def odometry(frames):
    poses = [np.eye(4)]
    for a, b in zip(frames, frames[1:]):
        forward = step(a, b)
        reverse = step(b, a)
        both = 0.5 * (forward + np.linalg.inv(reverse))
        # Project the average back to a proper rotation.
        both[:3, :3] = cv2.Rodrigues(cv2.Rodrigues(both[:3, :3])[0])[0]
        poses.append(both @ poses[-1])
    return np.array(poses)


def parallax(left, right, u, v, radii=(10, 15, 20, 24)):
    samples = []
    for r in radii:
        patch = left[v - r : v + r, u - r : u + r]
        region = right[v - r - 1 : v + r + 1, u - r - 100 : u + r - 12]
        corr = cv2.matchTemplate(region, patch, cv2.TM_CCOEFF_NORMED).max(axis=0)
        j = corr.argmax()
        d = 100 - j
        if 0 < j < len(corr) - 1:
            den = 2 * corr[j] - corr[j - 1] - corr[j + 1]
            if den > 0:
                d -= 0.5 * (corr[j + 1] - corr[j - 1]) / den
        samples.append(d)
    return np.median(samples)


def footprint(frame, car, observation):
    # Coarse body-axis azimuth and the visible surface were read by eye.
    u, v, angle, surface = observation
    w, length = car["width"], car["length"]
    axis = np.array([np.sin(np.radians(angle)), np.cos(np.radians(angle))])
    right = np.array([axis[1], -axis[0]])
    if surface == "profile":
        # This side-on car has glass and reflections. Use its full silhouette
        # width in the left view as a weak-perspective scale instead.
        start, end = 344, 636
        z = F * length / (end - start)
        center = np.array([((start + end) * 0.5 - U) * z / F - 0.062, z])
    else:
        z = FB / parallax(*frame, u, v)
        point = np.array([(u - U) * z / F - 0.062, z])
        if surface == "right_flank":
            center = point + right * w / 2
        else:
            center = point + axis * length / 2
            if surface == "lamp":
                center -= right * w * 0.34
    return np.array(
        [
            center + 0.5 * (s * axis * length + t * right * w)
            for s in (-1, 1)
            for t in (-1, 1)
        ]
    )


def transfer(points, transform):
    # Camera center and body mid-height account approximately for pitch and roll.
    cloud = np.c_[points[:, 0] + 0.062, np.ones(4), points[:, 1] + 0.0027, np.ones(4)]
    return (transform @ cloud.T).T[:, [0, 2]] - [0.062, 0.0027]


def transferred(spec, obs, frames, poses):
    boxes = {}
    for k, car in spec["cars"].items():
        i, *landmark = obs[k]
        boxes[k] = footprint(frames[i], car, landmark)
    jobs = {}
    for label, job in sorted(spec["sections"].items()):
        groups = []
        for side in ("left", "right"):
            group = {}
            for k in job[side]:
                matrix = poses[job["frame"]] @ np.linalg.inv(poses[obs[k][0]])
                group[k] = transfer(boxes[k], matrix)
            groups.append(group)
        jobs[label] = groups
    return jobs


def corridor(left, right):
    # At each permissible slope, the two extreme projections bind the strip.
    # Between changes of support, available width is affine in slope.
    slopes = [-0.65, 0.65]
    for side in [left, right]:
        dx, dz = (side[:, None] - side).reshape(-1, 2).T
        b = dx[dz != 0] / dz[dz != 0]
        slopes.extend(b[abs(b) <= 0.65])
    b = np.array(slopes)
    lo = (left[:, 0] - b[:, None] * (left[:, 1] - 12)).max(axis=1)
    hi = (right[:, 0] - b[:, None] * (right[:, 1] - 12)).min(axis=1)
    i = np.argmax(hi - lo)
    return [(lo[i] + hi[i]) / 2, b[i], hi[i] - lo[i]]


def projections(groups, proposals):
    # Cache the arrangements by the subset that actually changes this section.
    keys = sorted([*groups[0], *groups[1]])
    masks = np.zeros(len(proposals), dtype=np.int32)
    for i, car in enumerate(keys):
        masks += (proposals == car).any(axis=1).astype(np.int32) << i
    options = np.zeros((1 << len(keys), 3))
    for mask in np.unique(masks):
        moved = {car for i, car in enumerate(keys) if mask & (1 << i)}
        keep = [[box for k, box in group.items() if k not in moved] for group in groups]
        if all(keep):
            options[mask] = corridor(*map(np.vstack, keep))
    return options[masks]


def propose(jobs, count=3):
    cars = sorted({k for groups in jobs.values() for g in groups for k in g})
    triples = np.array(list(combinations(cars, count)))
    choices = np.stack([projections(g, triples) for g in jobs.values()], axis=1)
    return triples, choices


def place(spec, obs, frames, poses):
    jobs = transferred(spec, obs, frames, poses)
    triples, choices = propose(jobs)
    # Within ten centimetres of the best bottleneck, prefer the plan that
    # leaves more room over the whole drive. This is only a tie-breaker.
    widths = choices[:, :, 2]
    bottleneck = widths.min(axis=1)
    near = bottleneck >= bottleneck.max() - 0.10
    i = np.where(near, widths.sum(axis=1), -1).argmax()
    return {"move": triples[i].tolist(), "width": float(bottleneck[i])}


def solve(root):
    cv2.setNumThreads(1)
    cv2.setRNGSeed(147)
    spec = json.loads((root / "survey.json").read_text())
    obs = json.loads((HERE / "landmarks.json").read_text())
    frames = decode(root / "street.mp4")
    answers = place(spec, obs, frames, odometry(frames))
    (root / "answer.json").write_text(json.dumps(answers, indent=2) + "\n")


if __name__ == "__main__":
    solve(Path(sys.argv[1]))
