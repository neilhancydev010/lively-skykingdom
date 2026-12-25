"""Where every animal is, and how far: renders/preview/phase07_5/depth-and-composition.png; also checks the encoded three-loop file."""
import json
import pathlib
import subprocess
import sys

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/wildlife")]
from life_config import *

P, fr = ROOT / "renders/preview/phase07_5", 75
v = (cv2.imread(str(P / f"frames/{fr:04d}.png"), -1)[..., :3] / 257).astype(np.uint8)
v = cv2.resize(v, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
B = json.load(open(ROOT / "assets/wildlife/boxes.json"))
for n, c in {**BIRDS, **FLIES}.items():
    a = (np.load(ROOT / f"assets/wildlife/seq/{n}.npy", mmap_mode="r")[fr - 1, ..., 3] > .15).astype(np.uint8)
    k, _, st, ce = cv2.connectedComponentsWithStats(cv2.dilate(a, np.ones((7, 7))))
    for s, (x, y) in list(zip(st, ce))[1:]:
        p = (int((x + B[n][0]) * 1.5), int((y + B[n][1]) * 1.5))
        cv2.circle(v, p, 24, (255, 255, 255), 1, cv2.LINE_AA)
        t = f"{c['order']:.0f} m"
        for w, q in ((3, (0, 0, 0)), (1, (255, 255, 255))):
            cv2.putText(v, t, (p[0] + 28, p[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, .55, q, w, cv2.LINE_AA)
cv2.imwrite(str(P / "depth-and-composition.png"), v)
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(P / "05-three-loops.mp4"), "-vf", "scale=960:540", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
g = np.frombuffer(raw, np.uint8).reshape(-1, 540, 960).astype(np.int16)
s = np.array([np.abs(b - a).mean() for a, b in zip(g, g[1:])])
o = np.delete(s, [149, 299])
print(f"three loops: {len(g)} frames; ordinary step {np.median(o):.3f}, largest {o.max():.3f}; at the two joins {s[149]:.3f} and {s[299]:.3f} (of 255)")
