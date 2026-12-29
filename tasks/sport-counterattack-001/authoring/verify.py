"""Verify both original data sources, independently recompute the key, then check the marked runs."""

from build import maps, DIR
from pathlib import Path
import hashlib, json, sys
import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(DIR.parent / "solution"))
from solve import fit, invert, runners


def digest(b):
    return hashlib.sha256(b).hexdigest()


def raw(gsr, bas, video, r):
    with gsr.open("rb") as f:
        if gsr.stat().st_size > 23200001:
            f.seek(33300000)
        part = f.read(23200001)
    assert digest(part) == r["gsr"]
    assert digest(video.read_bytes()) == r["demo"]
    assert digest(bas.read_bytes()) == r["bas"]
    track = {}
    for entry in part.decode().split("\n        {\n")[1:-1]:
        if '"bbox_pitch"' not in entry:
            continue
        ob = json.loads("{\n" + entry.rstrip().rstrip(","))
        a = ob.get("attributes", {})
        if a.get("role") != "player":
            continue
        assert ob["image_id"].startswith("3903")
        frame = int(ob["image_id"][4:]) - 1
        if not 200 <= frame <= 704:
            continue
        xy = ob["bbox_pitch"]
        player = str(a["player_id"])
        team = r["players"][player]["team"]
        assert team == {"left": "blue", "right": "white"}[a["team"]]
        assert player not in track.setdefault(frame, {})
        track[frame][player] = [
            round(xy["x_bottom_middle"], 2),
            round(xy["y_bottom_middle"], 2),
        ]
    assert set(track) == set(range(200, 705))
    for f, players in track.items():
        assert set(players) == set(r["players"])
    for k, v in r["players"].items():
        assert v["points"] == [track[f][k] for f in range(200, 701, 25)]
    events = json.loads(bas.read_bytes())
    assert events["match_id"] == "117093" and events["fps"] == 25
    keep = [
        a
        for a in events["actions"]
        if a["gameTime"].startswith("1 - ") and 200 <= a["frame"] - 1 <= 704
    ]
    assert len(keep) == 13 and r["events"] == keep
    print("Verified 10100 tracking samples, 420 chart points and 13 play events.")
    return track


def key(r):
    x, y = maps(r)
    assert len(x) == len(y) == 20
    expected = [
        "THROW IN",
        "DRIVE",
        "HIGH PASS",
        "PASS",
        "DRIVE",
        "PASS",
        "PASS",
        "PASS",
        "PASS",
        "HIGH PASS",
        "DRIVE",
        "HIGH PASS",
        "SHOT",
    ]
    assert [e["label"] for e in r["events"]] == expected
    play = []
    for e in r["events"]:
        if e["label"] == "DRIVE":
            continue
        play.append(x[int(e["player_id"])])
        print(e["frame"] - 51, e["label"], play[-1])
    assert len(play) == 10
    answer = dict(channels={x[n]: y[n] for n in x}, play=play)
    assert answer == json.loads((DIR.parent / "tests/gt.json").read_text())
    print("All 20 channel pairs and all 10 play entries agree.")


def marks(track, r):
    q = fit()
    for team in ["blue", "white"]:
        ids = sorted(k for k, v in r["players"].items() if v["team"] == team)
        obs = runners(team)
        xy = np.array([[track[t + 50][n] for n in ids] for t in obs])
        uv = np.array(list(obs.values()))
        pred = invert(q, *uv.transpose(2, 0, 1))
        diff = np.linalg.norm(pred[:, :, None, :] - xy[:, None, :, :], axis=-1)
        ix, iy = linear_sum_assignment(np.nanmean(diff, axis=0))
        gaps = diff[:, ix, iy]
        print(
            team,
            np.isfinite(gaps).sum(),
            "marks. Distance from corresponding position (m), median / max",
            np.round([np.nanmedian(gaps), np.nanmax(gaps)], 3),
        )
        print(
            "Frames with a closer alternative for the group",
            [f for f, M in zip(obs, diff) if group_gain(M, iy) > 1e-5],
        )


def group_gain(dist, assignment):
    ok = np.isfinite(dist).all(axis=1)
    i, j = linear_sum_assignment(dist[ok])
    return dist[ok][i, assignment[ok]].sum() - dist[ok][i, j].sum()


if __name__ == "__main__":
    r = json.loads((DIR / "record.json").read_text())
    key(r)
    if len(sys.argv) > 1:
        marks(raw(*map(Path, sys.argv[1:]), r), r)
