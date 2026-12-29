"""Verify the public stimuli and locate every displayed scan without any seeds."""

import hashlib
import json
import re
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import cv2 as cv
import numpy as np
from scipy.fft import dct
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "authoring")]
from calibrate import build
from read import costs, references, scans, trace
from render import FPS


def plain(s):
    return " ".join(re.findall("[a-z]+", unicodedata.normalize("NFKC", s).lower()))


def check(folder):
    for line in (ROOT / "authoring/files.sha256").read_text().splitlines():
        h, name = line.split()
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == h
    meta = json.loads((folder / "meta_speech.json").read_text())
    good = [
        name
        for name, record in sorted(meta.items())
        if record["demographic"]["l1"] == "English"
        and all(
            record["overall quality"][k] == "5"
            for k in ("video snr", "aliasing", "blurring", "audio snr")
        )
    ]
    assert good[0] == "sub005"
    tasks = {r["prefix"] + "_video.mp4": r for r in meta[good[0]]["task"]}
    with ZipFile(folder / "stimuli.pptx") as z:
        links = {
            r.get("Id"): r.get("Target")
            for r in ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        }
        slides = ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldIdLst")
        attr = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

        def slide(n):
            doc = ET.fromstring(z.read("ppt/" + links[slides[n - 1].get(attr)]))
            return plain("".join(k.text or "" for k in doc.findall(".//{*}t")))

        table = (ROOT / "instruction.md").read_text()
        pairs = re.findall(r"^\| ([A-X]) \| (.+) \|$", table, re.M)
        assert len(dict(pairs)) == len(pairs) == 24
        labels = {phrase: card for card, phrase in pairs}
        utterances = []
        for line in (ROOT / "authoring/anchors.txt").read_text().splitlines():
            k, n, t, s = line.split(" ", 3)
            assert s in slide(int(n)) and s in slide(int(n) - 103)
            assert (
                int(n)
                in {
                    5: range(179, 183),
                    6: range(184, 187),
                    7: (188, 189),
                    8: (191, 192),
                    9: (194, 195),
                    10: (197, 198),
                }[int(k)]
            )
            utterances.append((k, round(float(t) * FPS) - 112, labels[s]))
    assert len(set(r[-1] for r in utterances)) == 24
    raw = {}
    for k in sorted({x[0] for x in utterances}):
        for take in [1, 2]:
            f = next(folder.glob(f"sub005_2drt_{k}_*_r{take}_video.mp4"))
            assert tasks[f.name]["file"] == "exist" and not tasks[f.name]["note"]
            if take != 2:
                continue
            cap = cv.VideoCapture(str(f))
            assert abs(cap.get(cv.CAP_PROP_FPS) - FPS) < 0.001
            buf = []
            while True:
                ok, image = cap.read()
                if not ok:
                    break
                buf.append(image[5:47, 15:67, 0].copy())
            cap.release()
            raw[k] = np.stack(buf)
    assert np.array_equal(trace(build(folder)), references())
    print("All source digests, slides, metadata and first-take references checked.")
    actual = scans(ROOT / "environment/assets/input.mp4").astype(np.float32)

    def stack(offset):
        return np.stack(
            [raw[k][i + offset : i + offset + 225] for k, i, _ in utterances]
        ).astype(np.float32)

    # Every decoded frame must correspond to the claimed raw window.
    diff = cdist(actual.reshape(24, -1), stack(0).reshape(24, -1)) / np.sqrt(
        225 * 42 * 52
    )
    nearest = diff.argmin(1)
    assert len(set(nearest)) == 24
    ordered = np.sort(diff, axis=1)
    assert ordered[:, 0].max() < ordered[:, 1].min()
    lag = np.array(
        [
            np.mean((actual - stack(delta)[nearest]) ** 2, axis=(1, 2, 3))
            for delta in range(-5, 6)
        ]
    )
    assert np.all(lag.argmin(0) == 5)
    print(
        "RMS true maximum and alternative minimum",
        ordered[:, 0].max(),
        ordered[:, 1].min(),
    )
    print("Lags from -5 through 5, zero wins for all 24 excerpts.")
    answer = [utterances[i][-1] for i in nearest]
    assert dict(phrases=answer) == json.loads((ROOT / "tests/gt.json").read_text())
    print("All 24 source windows agree with the rendered movie and key.")
    return utterances


def features(path, center):
    # Audio used for corroboration only. No audio enters the task.
    wave = np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(path),
                "-vn",
                "-ar",
                "16000",
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "<f4",
    )
    idx = (
        round(center * 16000)
        + np.arange(-1320, 1321, 30)[:, None] * 16
        + np.arange(-200, 200)
    )
    s = np.abs(np.fft.rfft(wave[idx] * np.hanning(400), n=512)) ** 2
    mel = lambda hz: 2595 * np.log10(1 + hz / 700)
    centers = np.linspace(mel(80), mel(7600), 32)
    bins = mel(np.fft.rfftfreq(512, 1 / 16000))
    filt = np.maximum(
        0, 1 - np.abs(bins[None, :] - centers[:, None]) / (centers[1] - centers[0])
    )
    return dct(np.log(s @ filt.T + 1e-8), axis=1, norm="ortho")[:, 1:14]


def corroborate(folder, records):
    mats = []
    for take, file in [(1, "calibration.txt"), (2, "anchors.txt")]:
        features_all = []
        for line in (ROOT / "authoring" / file).read_text().splitlines():
            fields = line.split()
            f = next(folder.glob(f"sub005_2drt_{fields[0]}_*_r{take}_video.mp4"))
            features_all.append(features(f, float(fields[1 if take == 1 else 2])))
        mats.append(np.array(features_all))
    row, col = linear_sum_assignment(costs(*mats))
    print(
        "Separate first- to second-take audio alignment",
        sum(row == col),
        "of",
        len(records),
    )
    print("Incorrect source cards", [records[i][2] for i in row if i != col[i]])


if __name__ == "__main__":
    source = Path(sys.argv[1])
    corroborate(source, check(source))
