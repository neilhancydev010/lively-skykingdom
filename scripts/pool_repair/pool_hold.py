"""Pool repair, map. .venv/bin/python scripts/pool_repair/pool_hold.py   Writes assets/pool_repair/pool_hold.png (same box as the Phase 4 pool maps).
Cause of the dotted line: the near-flowers layer was cut out with a soft edge. In that edge its colours are exaggerated, so that flowers over
STILL pool give back the painting exactly. Phase 4 calms the ripples at the hard outline of the pool, but the soft edge reaches several pixels
further, so ripples moved the pool under those colours and the sum came out wrong: single light and dark dots.
The map is 0 where such an edge pixel lies and rises to 1 within a few pixels. It only scales the ripple movement; no picture is changed."""
import pathlib

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
X0, Y0, X1, Y1 = 0, 692, 1400, 941
f = cv2.imread(str(ROOT / "assets/layers/19_near_flowers.png"), -1).astype(np.float32) / 65535
cut = ((f[..., 3] > .004) & (f[..., 3] < .998)).astype(np.uint8)
d = cv2.distanceTransform(1 - cut, cv2.DIST_L2, 5)
t = np.clip((d - 1.5) / 9, 0, 1)
hold = (t * t * (3 - 2 * t))[Y0:Y1, X0:X1]
out = ROOT / "assets/pool_repair/pool_hold.png"
cv2.imwrite(str(out), np.repeat((hold * 65535 + .5).astype(np.uint16)[..., None], 3, 2))
pool = cv2.imread(str(ROOT / "assets/layers/11_pool.png"), -1)[Y0:Y1, X0:X1, 3] > 60000
vis = pool & (f[Y0:Y1, X0:X1, 3] < .5)
print(f"HOLD {int((hold[vis] < .99).sum())} of {int(vis.sum())} visible pool px calmed ({100 * (hold[vis] < .99).mean():.1f}%)")
