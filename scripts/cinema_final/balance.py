"""Measures how the brightness of the whole picture drifts over the loop and writes the counterweight, assets/cinema_final/balance.npy.
Run on frames rendered WITHOUT a balance file, then cinema_maps.py, build_cinema_scene.py and render again. balance.py FRAMES_DIR"""
import pathlib, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
LW = np.float32([.0722, .7152, .2126])
with ThreadPoolExecutor(6) as ex:
    b = np.array(list(ex.map(lambda f: (cv2.imread(str(pathlib.Path(sys.argv[1]) / f"{f:04d}.png"), -1)[..., :3] @ LW / 65535).mean(), range(1, 151))))
q = np.fft.rfft(b / b.mean() - 1)
q[5:] = 0                                              # whole cycles only, so the loop stays exact
g = 1 - 1.55 * np.fft.irfft(q, 150)                    # brightness on screen is steeper than light: about 1/2.2, less what the tone curve adds
np.save(ROOT / "assets/cinema_final/balance.npy", g.astype(np.float32))
print("BALANCE drift %.2f%%, counterweight %.4f to %.4f" % (100 * np.ptp(b) / b.mean(), g.min(), g.max()))
