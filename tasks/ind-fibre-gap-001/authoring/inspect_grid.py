"""Print a local SVG for reviewing the recovered field arrangement at the measured pitch."""

from pathlib import Path
import base64
import sys
import numpy as np

sys.path.insert(0, str(Path("solution").resolve()))
from solve import photos, find, blend

a = Path("environment/assets")
arcs = [find(photo) for photo in photos(a)]
layout, _, adjusted = blend(arcs)
pitch = 461
skew = adjusted[2]
print(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="1160" viewBox="0 0 4300 4300">'
)
print('<rect width="100%" height="100%" fill="#14232e"/>')
for i, j in np.ndindex(layout.shape):
    v = layout[i, j]
    x = 120 + i * pitch - j * skew
    y = 60 + j * pitch + i * skew
    if v == 80:
        print(f'<rect x="{x}" y="{y}" width="368" height="368" fill="#ffd49c"/>')
        tag = f"({i + 1}, {j + 1})"
    else:
        path = a / f"field{v + 1:02}.png"
        print(
            f'<image x="{x}" y="{y}" width="368" height="368" href="data:image/png;base64,{base64.b64encode(path.read_bytes()).decode()}"/>'
        )
        tag = str(v + 1)
    print(
        f'<text x="{x + 184}" y="{y + 423}" text-anchor="middle" font-size="48" font-family="sans-serif" fill="white">{tag}</text>'
    )
print("</svg>")
