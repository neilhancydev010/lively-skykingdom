"""Phase 5 review clips from the rendered frames. Run: .venv/bin/python scripts/vegetation/veg_previews.py
Every clip is exactly one 150-frame loop at 30 fps."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

import branch_hierarchy as bh
from fractal_tree_system import draw
from plant_distribution import *

P = ROOT / "renders/preview/phase05"
rd = lambda p: (cv2.imread(str(p), -1)[..., :3] / 257 + .5).astype(np.uint8)
with ThreadPoolExecutor(6) as ex:
    V = np.stack(list(ex.map(lambda f: rd(P / f"frames/{f:04d}.png"), range(1, 151))))
I = rd(P / "parts/veg_off.png")


def clip(name, frames, crf=15):
    f = None
    for a in frames:
        a = a[: a.shape[0] // 2 * 2, : a.shape[1] // 2 * 2]
        if f is None:
            f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-r", "30", "-i", "-", "-an", "-c:v", "libx264",
                                  "-preset", "medium", "-crf", str(crf), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                                  "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(P / name)], stdin=subprocess.PIPE)
        f.stdin.write(np.ascontiguousarray(a).tobytes())
    f.stdin.close()
    assert f.wait() == 0, name
    return name


def label(a, t):
    a = np.ascontiguousarray(a)
    cv2.putText(a, t, (13, 27), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(a, t, (12, 26), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1, cv2.LINE_AA)
    return a


Z = lambda a, b, w, h: cv2.resize(a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], (w, h), interpolation=cv2.INTER_CUBIC)
full = lambda a: cv2.resize(a, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
tree = json.load(open(OUT / "tree.json"))
t = dict(pos=np.array(tree["pos"]), parent=np.array(tree["parent"]), level=np.array(tree["level"]))
move = np.moveaxis(bh.series(np.moveaxis(np.load(P / "parts/tree_motion.npz")["u"], 1, -1), SWAY), -1, 0)


def branches():
    b = (440, 10, 340, 175)
    for k in range(150):
        top = Z(V[k], b, 1360, 700)
        low = (Z(I, b, 1360, 700) * .35).astype(np.uint8)
        low = draw(low, t["pos"] + 6 * move[k], t, 4, b[:2])
        yield np.hstack([label(cv2.resize(top, (952, 490), interpolation=cv2.INTER_AREA), "rendered"), label(cv2.resize(low, (952, 490), interpolation=cv2.INTER_AREA), "skeleton, movement x6: orange limb, yellow, green, blue twigs")])


def light():
    b = (130, 85, 170, 135)
    m = V[:, b[1]:b[1] + b[3], b[0]:b[0] + b[2]].astype(np.float32).mean(0)
    for a in V:
        c = a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]].astype(np.float32)
        yield np.hstack([label(cv2.resize(np.clip(x, 0, 255).astype(np.uint8), (850, 675), interpolation=cv2.INTER_CUBIC), s) for x, s in ((c, "sun through the leaves"), (m + (c - m) * 3, "change x3, to make it visible"))])


def glow():
    off, on = rd(P / "parts/noglow.png"), rd(P / "frames/0040.png")
    A = (cv2.imread(str(P / "frames/0040.png"), -1)[..., :3].astype(np.float32) - cv2.imread(str(P / "parts/noglow.png"), -1)[..., :3]) / 257
    for a in V:
        out = []
        for b, n in (((0, 515, 130, 90), "slope patch"), ((0, 765, 130, 90), "near patch")):
            g = Z(np.clip(A * 25, 0, 255).astype(np.uint8), b, 650, 450)
            out.append(np.hstack([label(Z(a, b, 650, 450), n + ", as delivered"), label(Z(off, b, 650, 450), "glow off (still)"), label(g, "the glow alone, x25")]))
        yield np.vstack(out)


def wind():
    """The gust field itself over the scene, beside the result."""
    y, x = np.mgrid[:H:4, :W:4]
    D = np.full(x.shape, np.nan)
    q = np.zeros(x.shape)
    for n in ("bank", "ruins_near", "pool_rim", "shrub", "tree_leaves", "near_flowers"):
        on = (layer(n)[1] > .5)[::4, ::4] & (plant_mask(n) > .15)[::4, ::4]
        q[on] = bh.delay(x, y, PLANTS[n]["depth"], PLANTS[n]["wind"])[on]
        D[on] = 1
    far = load16(OUT / "far_and_glow.png")[::4, ::4, 0] > .2
    q[far & np.isnan(D)], D[far & np.isnan(D)] = bh.delay(x, y, FAR["depth"], FAR["wind"])[far & np.isnan(D)], 1
    C = bh.spectrum(q)
    base = cv2.cvtColor(cv2.cvtColor(I, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) * .45
    for k in range(150):
        g = np.real(C @ np.exp(2j * np.pi * np.array(SWAY) * k / 150)) * ~np.isnan(D)
        g = cv2.resize(g.astype(np.float32), (W, H))[..., None]
        o = base + np.maximum(g, 0) * np.array([40, 190, 230]) * .8 + np.maximum(-g, 0) * np.array([190, 90, 20]) * .8
        yield np.hstack([label(cv2.resize(np.clip(o, 0, 255).astype(np.uint8), (960, 540), interpolation=cv2.INTER_AREA), "wind on each plant: gold gust, blue lull"),
                         label(cv2.resize(V[k], (960, 540), interpolation=cv2.INTER_AREA), "result")])


jobs = [("01-foreground-tree.mp4", lambda: (Z(a, (0, 0, 800, 270), 1600, 540) for a in V)), ("02-branch-hierarchy.mp4", branches),
        ("03-leaf-movement.mp4", lambda: (np.hstack([label(Z(I, (690, 85, 80, 95), 720, 855), "at rest"), label(Z(a, (690, 85, 80, 95), 720, 855), "moving")]) for a in V)),
        ("04-foreground-plants.mp4", lambda: (np.vstack([Z(a, (0, 0, 800, 260), 1600, 520), np.hstack([Z(a, (0, 755, 420, 186), 903, 400), Z(a, (630, 615, 400, 160), 697, 279 + 121)])]) for a in V)),
        ("05-middle-and-far.mp4", lambda: (np.hstack([label(Z(a, (0, 200, 280, 280), 800, 800), "ruins and ivy, 49 m"), label(Z(a, (1380, 360, 290, 280), 829, 800), "plateau woods, 408 m: light only")]) for a in V)),
        ("06-grass-and-small-plants.mp4", lambda: (np.vstack([label(Z(a, (0, 480, 420, 215), 1470, 752), "flower slope"), np.hstack([label(Z(a, (490, 555, 100, 60), 735, 441), "grass at the ledge"), label(Z(a, (1190, 800, 170, 102), 735, 441), "pool rim")])]) for a in V)),
        ("07-leaf-light.mp4", light), ("08-glowing-flowers.mp4", glow), ("09-wind.mp4", wind), ("10-water-and-plants.mp4", lambda: (full(a) for a in V))]
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(lambda j: clip(j[0], j[1]()), jobs):
        print(r)
