"""Optional source retrieval for reviewers. Keep originals outside the task tree."""

import argparse
import hashlib
import zlib
from pathlib import Path
from urllib.request import Request, urlopen

# Inclusive raw DEFLATE spans, excluding local ZIP headers, in Figshare file 26416990.
SPANS = {
    "sub005_2drt_05_shibboleth_r1_video.mp4": (158378170, 159368866),
    "sub005_2drt_05_shibboleth_r2_video.mp4": (170423413, 171421047),
    "sub005_2drt_06_rainbow_r1_video.mp4": (159368978, 160779245),
    "sub005_2drt_06_rainbow_r2_video.mp4": (171421159, 172815027),
    "sub005_2drt_07_grandfather1_r1_video.mp4": (160779362, 161921314),
    "sub005_2drt_07_grandfather1_r2_video.mp4": (172815144, 173905901),
    "sub005_2drt_08_grandfather2_r1_video.mp4": (161921431, 162942455),
    "sub005_2drt_08_grandfather2_r2_video.mp4": (173906018, 174876107),
    "sub005_2drt_09_northwind1_r1_video.mp4": (162942570, 163724635),
    "sub005_2drt_09_northwind1_r2_video.mp4": (174876222, 175657023),
    "sub005_2drt_10_northwind2_r1_video.mp4": (163724750, 164684138),
    "sub005_2drt_10_northwind2_r2_video.mp4": (175657138, 176582601),
}
SMALL = {"stimuli.pptx": 26388151, "meta_speech.json": 26388150}


def download(name):
    if name in SMALL:
        number = SMALL[name]
        headers = {}
        limit = 1_000_000
    else:
        number = 26416990
        start, end = SPANS[name]
        headers = {"Range": f"bytes={start}-{end}"}
        limit = end - start + 1
    request = Request(
        f"https://ndownloader.figshare.com/files/{number}", headers=headers
    )
    with urlopen(request, timeout=90) as response:
        if headers and (
            response.status != 206
            or response.headers.get("Content-Range")
            != f"bytes {start}-{end}/2552272426"
        ):
            raise RuntimeError(
                "Range request unavailable. See SOURCE.md for manual retrieval."
            )
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError("Unexpected response length")
    if name in SMALL:
        return body
    decoder = zlib.decompressobj(-15)
    raw = decoder.decompress(body, 2_000_000)
    if not decoder.eof or decoder.unused_data:
        raise ValueError("Expected one exact compressed member")
    return raw


def main(folder):
    manifest = Path(__file__).resolve().parent.parent / "files.sha256"
    folder.mkdir(exist_ok=True, parents=True)
    for line in manifest.read_text().splitlines():
        sha, name = line.split()
        path = folder / name
        data = path.read_bytes() if path.exists() else download(name)
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f"Digest mismatch for {name}")
        if not path.exists():
            with path.open("xb") as output:
                output.write(data)
        print(name, "OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
