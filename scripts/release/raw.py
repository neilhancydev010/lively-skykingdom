"""Finished frames to one uncompressed 1920x1080 yuv420p film. raw.py FRAMES_DIR OUT.yuv   Exactly 150 frames; the last must not repeat the first."""
import pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from clips import full
D = pathlib.Path(sys.argv[1])
CRISP = .25                                             # gives back what enlarging from 1672 to 1920 softens


def crisp(a):
    y = cv2.cvtColor(a, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    q = y[..., 0]
    k = np.ones((3, 3), np.uint8)
    y[..., 0] = np.clip(q + CRISP * (q - cv2.GaussianBlur(q, (0, 0), 1)), cv2.erode(q, k), cv2.dilate(q, k))      # never past a neighbour: no halo
    return cv2.cvtColor(np.clip(y + .5, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)


rd = lambda f: crisp(full((cv2.imread(str(D / f"{f:04d}.png"), -1)[..., :3] / 257 + .5).astype("uint8")))
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-f", "rawvideo", sys.argv[2]], stdin=subprocess.PIPE)
with ThreadPoolExecutor(6) as ex:
    for a in ex.map(rd, range(1, 151)):
        p.stdin.write(a.tobytes())
p.stdin.close()
sys.exit(p.wait())
