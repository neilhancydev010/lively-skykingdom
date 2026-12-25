#!/usr/bin/env python3
"""Check a rendered image sequence for a loop seam, flicker and frozen frames.

usage: check_loop.py DIR [--expect 150]
Needs numpy and OpenImageIO. Exit code 1 means the sequence failed.
"""
import argparse
import pathlib
import sys

import numpy as np
import OpenImageIO as oiio


def load(p):
    buf = oiio.ImageBuf(str(p))
    if buf.has_error:
        sys.exit(f"cannot read {p}: {buf.geterror()}")
    px = buf.get_pixels(oiio.FLOAT)
    if px is None:
        sys.exit(f"cannot read {p}")
    return px[..., :3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--expect", type=int, default=150)
    a = ap.parse_args()
    files = sorted(p for p in pathlib.Path(a.dir).iterdir()
                   if p.suffix.lower() in (".png", ".exr"))
    if len(files) != a.expect:
        sys.exit(f"FAIL: {len(files)} frames, expected {a.expect}")
    first = prev = load(files[0])
    steps, means = [], [first.mean()]
    for p in files[1:]:
        cur = load(p)
        steps.append(float(np.abs(cur - prev).mean()))
        means.append(cur.mean())
        prev = cur
    seam = float(np.abs(first - prev).mean())
    steps, means = np.array(steps), np.array(means)
    med = float(np.median(steps))
    # Second difference of brightness: slow drift is fine, frame-to-frame jumps are not.
    jump = float(np.abs(np.roll(means, -1) - 2 * means + np.roll(means, 1)).max())
    problems = []
    if seam > max(steps.max() * 1.1, 1e-6):
        problems.append("seam step is larger than any normal step")
    if steps.min() < 1e-7:
        problems.append("two consecutive frames are identical")
    if med and steps.max() > 3 * med:
        problems.append(f"motion spike after frame {int(steps.argmax()) + 1}")
    if jump > 0.002:
        problems.append("brightness jump (flicker)")
    print(f"frames {len(files)} | median step {med:.6f} | max step {steps.max():.6f}"
          f" | seam {seam:.6f} | brightness jump {jump:.6f}")
    print("FAIL: " + "; ".join(problems) if problems else "PASS")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
