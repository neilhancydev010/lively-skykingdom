#!/usr/bin/env python3
"""Phase 1, step 1: raw depth and one label per pixel. Run: .venv/bin/python scripts/phase01_masks.py"""
import json

from phase01_common import *

I = source()
raw_path = DEPTH / "depth_raw_da2.png"
if not raw_path.exists():
    net = cv2.dnn.readNetFromONNX(str(ROOT / "models/depth-anything-v2-small/model.onnx"))
    x = (cv2.resize(I, (1666, 938), interpolation=cv2.INTER_CUBIC) - [.485, .456, .406]) / [.229, .224, .225]
    net.setInput(x.transpose(2, 0, 1)[None].astype(np.float32))
    d = cv2.resize(np.squeeze(net.forward()), (W, H), interpolation=cv2.INTER_CUBIC)
    save16(raw_path, (d - d.min()) / (d.max() - d.min()))
D = load16(raw_path)
# The left ruins and ledge are farther than the bank, so they need a lower cut than the rest.
near = np.where(poly([(0, 215), (285, 215), (285, 452), (0, 452)]), D > .075,
                np.where(poly([(0, 453), (285, 453), (345, 455), (500, 480), (500, 565), (640, 565), (640, 660), (0, 660)]), D > .118, D > .2))
right = poly([(1100, 0), (W, 0), (W, H), (1482, H), (1340, 838), (1100, 800)])
near &= ~right

NAMES = ["sky", "cloud_sea"] + FAR + NEAR + WATER
ID = {n: i + 1 for i, n in enumerate(NAMES)}


def snap(names, domain, base=None, shrink=5):
    """Seed each outline's core, then let a watershed find the image edge between the cores."""
    order = np.zeros((H, W), np.int32)
    if base is not None:
        order[:] = base
    for n in names:
        order[poly(*O[n])] = ID[n]
    seeds = np.zeros((H, W), np.int32)
    for v in np.unique(order):
        if v:
            seeds[morph(order == v, -shrink)] = v
    seeds[~domain] = 0
    img = (cv2.bilateralFilter((I * 255).astype(np.uint8), 5, 25, 3)).copy()
    out = cv2.watershed(img, seeds.copy())
    # Ridge pixels take the outline's own label.
    return np.where(out > 0, out, order)


base = np.full((H, W), ID["sky"], np.int32)
base[poly([(200, 395), (395, 400), (560, 402), (610, 432), (735, 424), (900, 560), (W, 700), (W, H), (0, H), (0, 395)])] = ID["cloud_sea"]
far = snap(FAR, np.ones((H, W), bool), base, 4)
nb = np.zeros((H, W), np.int32)
nr = snap(NEAR, near, nb, 4)
# A foreground pixel outside every outline takes its nearest foreground label.
inside = np.zeros((H, W), bool)
for n in NEAR:
    inside |= poly(*O[n])
from scipy import ndimage as ndi
idx = ndi.distance_transform_edt(~inside, return_indices=True)[1]
nr = np.where(inside, nr, nr[idx[0], idx[1]])
lab = np.where(near, nr, far)
lab[poly(*O["pool"]) & ~near] = ID["pool"]
# Sky and mountain show through the two arches of the far-right ruin.
lab[poly([(1613,372),(1614,345),(1618,335),(1624,332),(1628,340),(1629,360),(1626,372)], [(1642,372),(1643,345),(1647,336),(1650,342),(1651,362),(1648,372)])] = ID["mountain"]
for n in WATER:
    m = poly(*O[n])
    if n not in ("cascade", "lily_pads"):
        m &= ~near
    lab[m] = ID[n]
# Stray leaves the depth model missed: dark specks on bright sky close to the tree or arches.
leafy = np.isin(lab, [ID["tree"], ID["arches"], ID["bushes"]])
sky = (lab == ID["sky"]) | (lab == ID["cloud_sea"])
est = fill(I, sky & ~morph(leafy, 6))
speck = sky & morph(leafy, 16) & (lum(I) < lum(est) - .17) & poly([(0, 0), (800, 0), (800, 215), (290, 215), (290, 440), (0, 440)])
at = ndi.distance_transform_edt(~leafy, return_indices=True)[1]
lab[speck] = lab[at[0], at[1]][speck]
yy, xx = np.mgrid[0:H, 0:W]
lab[(lab == ID["sky"]) & (yy > 404) & (xx > 265)] = ID["cloud_sea"]
assert (lab > 0).all()
cv2.imwrite(str(MASKS / "semantic_ids.png"), lab.astype(np.uint8))
json.dump({n: int(i) for n, i in ID.items()}, open(MASKS / "semantic_ids.json", "w"), indent=1)

rng = np.random.default_rng(5)
hsv = np.zeros((1, len(NAMES) + 1, 3), np.uint8)
hsv[0, :, 0] = (np.arange(len(NAMES) + 1) * 67) % 180
hsv[0, :, 1] = 150 + 100 * (np.arange(len(NAMES) + 1) % 2)
hsv[0, :, 2] = 255 - 70 * (np.arange(len(NAMES) + 1) % 3 == 0)
pal = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)[0].astype(np.float32) / 255
col = pal[lab]
edge = (lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1))
over = I * .62 + col * .38
over[edge] = 1
seg = (col * 255).astype(np.uint8).copy()
for n in NAMES:
    m = (lab == ID[n]).astype(np.uint8)
    dt = cv2.distanceTransform(cv2.copyMakeBorder(m, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)[1:-1, 1:-1]
    y, x = np.unravel_index(dt.argmax(), dt.shape)
    x = int(np.clip(x - 4 * len(n), 2, W - 9 * len(n)))
    for c, t in (((0, 0, 0), 4), ((255, 255, 255), 1)):
        cv2.putText(seg, n, (x, int(y) + 5), cv2.FONT_HERSHEY_SIMPLEX, .48, c, t, cv2.LINE_AA)
save8(PREV / "semantic-map.png", seg.astype(np.float32) / 255)
save8(PREV / "semantic-overlay.png", over)
print({n: int((lab == ID[n]).sum()) for n in NAMES})
