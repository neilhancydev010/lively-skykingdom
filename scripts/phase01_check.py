#!/usr/bin/env python3
"""Phase 1 previews and acceptance checks. Run after phase01_layers.py."""
import hashlib
import json

from phase01_common import *

I = source()
names = [n[3:-4] for n in json.load(open(LAYERS / "stack.json"))["back_to_front"]]
LY = []
for i, n in enumerate(names):
    x = load16(LAYERS / f"{i:02d}_{n}.png")
    LY.append((to_lin(x[..., :3]), x[..., 3]))


def comp(idx, back=None, shift=None):
    C = np.zeros((H, W, 3), np.float32) if back is None else np.broadcast_to(np.float32(back), (H, W, 3)).copy()
    for i in idx:
        F, a = LY[i]
        if shift and names[i] in shift:
            dx, dy = shift[names[i]]
            T = np.float32([[1, 0, dx], [0, 1, dy]])
            F, a = (cv2.warpAffine(v, T, (W, H), borderMode=cv2.BORDER_REFLECT) for v in (F, a))
        C = F * a[..., None] + C * (1 - a[..., None])
    return to_srgb(C)


def label(im, t):
    im = np.ascontiguousarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))
    for c, w in ((0, 5), (255, 2)):
        cv2.putText(im, t, (10, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (c, c, c), w, cv2.LINE_AA)
    return im.astype(np.float32) / 255


def sheet(ims, cols, size):
    ims = [cv2.resize(x, size, interpolation=cv2.INTER_AREA) for x in ims]
    while len(ims) % cols:
        ims.append(np.zeros_like(ims[0]))
    return np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)])


ix = {n: i for i, n in enumerate(names)}
if __name__ == "__main__":
    save8(PREV / "layer-stack.png", sheet([label(comp([i], (.18, .18, .18)), f"{i:02d} {n}") for i, n in enumerate(names)], 4, (627, 353)))
    save8(PREV / "mask-sheet.png", sheet([label(np.repeat(LY[i][1][..., None], 3, 2), f"{i:02d} {n}") for i, n in enumerate(names)], 4, (627, 353)))
    cuts = [("sky", 1), ("+ mountain, clouds, far lands", 4), ("+ cloud sea, plateau", 6), ("+ castle, falls, front cloud", 9),
            ("+ near ruins, bank, pool", 14), ("all but tree and flowers", 16)]
    save8(PREV / "occlusion-plates.png", sheet([label(comp(range(k)), t) for t, k in cuts], 2, (1254, 706)))
    tree = [ix["tree_limbs"], ix["tree_leaves"]]
    save8(PREV / "tree-on-grey.png", comp(tree, (.18,) * 3)[:320, :800])
    save8(PREV / "tree-on-magenta.png", comp(tree, (.8, 0, .8))[:320, :800])
    full = comp(range(len(names)))
    save8(PREV / "comparison.png", np.vstack([label(I, "original"), label(full, "rebuilt from layers"),
                                              label(np.clip(np.abs(full - I) * 50, 0, 1), "difference x50")]))
    wind = {"tree_leaves": (5, 2), "tree_limbs": (2, 1), "shrub": (5, 0), "near_flowers": (5, 1),
            "cloud_front": (7, 0), "cloud_sea": (5, 0), "cloud_mid": (4, 0)}
    save8(PREV / "shift-test.png", comp(range(len(names)), shift=wind))
    moved = comp(range(len(names)), shift=wind)
    rows = []
    for x0, y0 in ((430, 40), (90, 60), (20, 230), (690, 600), (1240, 420), (1230, 620), (690, 400), (0, 760)):
        c = [cv2.resize(z[y0:y0 + 180, x0:x0 + 320], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC) for z in (I, moved)]
        rows.append(np.hstack([label(c[0], "original"), label(c[1], "layers shifted")]))
    save8(PREV / "edge-inspection.png", np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, 8, 2)]))
    e = np.abs(full - I)
    res = {"rebuild mean": float(e.mean()), "rebuild max": float(e.max()),
           "source unchanged": hashlib.sha256(SRC.read_bytes()).hexdigest() == SHA,
           "uncovered pixels": int((sum(a for _, a in LY) < 1).sum())}
    print(json.dumps(res, indent=1))
