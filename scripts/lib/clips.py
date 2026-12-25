"""Preview clips and stills shared by Phase 6 and 7: one 150-frame loop at 30 fps, H.264, no sound."""
import subprocess
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np


def load(folder, last=150, step=1):
    rd = lambda f: (cv2.imread(str(folder / f"{f:04d}.png"), -1)[..., :3] / 257 + .5).astype(np.uint8)
    with ThreadPoolExecutor(6) as ex:
        return np.stack(list(ex.map(rd, range(1, last + 1, step))))


def clip(path, frames, crf=15):
    f = n = None
    for n, a in enumerate(frames, 1):
        a = np.ascontiguousarray(a[: a.shape[0] // 2 * 2, : a.shape[1] // 2 * 2])
        if f is None:
            f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-r", "30", "-i", "-", "-an", "-c:v", "libx264",
                                  "-preset", "medium", "-crf", str(crf), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                                  "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
        f.stdin.write(a.tobytes())
    f.stdin.close()
    assert f.wait() == 0 and n == 150, (path, n)
    return path.name


def label(a, t):
    a = np.ascontiguousarray(a)
    cv2.putText(a, t, (13, 27), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(a, t, (12, 26), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1, cv2.LINE_AA)
    return a


crop = lambda a, b, w, h: cv2.resize(a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], (w, h), interpolation=cv2.INTER_CUBIC)
full = lambda a: cv2.resize(a, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
half = lambda a: cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA)
