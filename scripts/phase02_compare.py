#!/usr/bin/env python3
"""Measure parts/match.png against the source. Prints JSON; exits 1 outside the limits."""
import json
import sys

from phase01_common import *

R = ROOT / "renders/preview/phase02/parts/match.png"
a, b = load16(R)[..., :3], source()[..., :3]
e = np.abs(a - b).max(-1)
(dx, dy), conf = cv2.phaseCorrelate(lum(b).astype(np.float32), lum(a).astype(np.float32))
res = dict(mean=float(e.mean()), p99=float(np.percentile(e, 99)), max=float(e.max()), over_1_step=float((e > 1 / 255).mean()),
           over_5_steps=float((e > 5 / 255).mean()), shift_px=[round(dx, 4), round(dy, 4)])
print(json.dumps(res))
if __name__ == "__main__":
    sys.exit(not (res["mean"] < .002 and res["p99"] < .02 and max(map(abs, res["shift_px"])) < .1))
