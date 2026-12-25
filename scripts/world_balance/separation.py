"""Do the animals stand out from what is round them? Contrast divided by how busy the background is within 20 px."""
import json
import cv2
import numpy as np
L = np.array([.0722, .7152, .2126])
for lab, q, fr, off in (("before", "wildlife", "phase07_75/frames", "phase07_5/off"), ("now", "world_balance", "phase08/frames", "phase08/off")):
    B, out = json.load(open(f"assets/{q}/boxes.json")), []
    im = {f: [cv2.imread(f"renders/preview/{d}/{f:04d}.png", -1)[..., :3].astype("f4") / 257 for d in (fr, off)] for f in range(1, 151, 10)}
    for n, (x0, y0, x1, y1) in B.items():
        A, r, bg = np.load(f"assets/{q}/seq/{n}.npy", mmap_mode="r"), [], []
        for f, (v, o) in im.items():
            a = np.asarray(A[f - 1][..., 3], "f4")
            k, lb, st, ce = cv2.connectedComponentsWithStats((a > .12).astype("u1"))
            for i in range(1, k):
                m = (lb == i) & (a > .35)
                if m.sum() < 2:
                    continue
                cx, cy = int(ce[i][0]) + x0, int(ce[i][1]) + y0
                w = o[max(0, cy - 20):cy + 21, max(0, cx - 20):cx + 21] @ L
                hf = (w - cv2.GaussianBlur(w, (0, 0), 8)).std()                      # busy detail, not smooth sky colour
                r.append(np.percentile(abs((v - o)[y0:y1, x0:x1] @ L)[m], 75) / max(hf, 1)); bg.append(hf)
        out.append(f"{n} {np.median(r):.1f} (background {np.median(bg):.1f})")
    print(f"NOTE  separation {lab}: " + ", ".join(out))
