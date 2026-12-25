"""Phase 4 review clips and sheets from the rendered frames. Run: .venv/bin/python scripts/water/water_previews.py
Every clip is exactly one 150-frame loop at 30 fps, so any player set to repeat shows the real loop."""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
from config import *
from phase01_common import MASKS, ROOT, blur, cv2, load16, morph, np, source

P = ROOT / "renders/preview/phase04"
A = ROOT / "assets/water"
with ThreadPoolExecutor(6) as ex:
    V = list(ex.map(lambda f: (cv2.imread(str(P / f"frames/{f:04d}.png"), -1)[..., :3] / 257 + .5).astype(np.uint8), range(1, 151)))
V = np.stack(V)
I = (source()[..., ::-1] * 255 + .5).astype(np.uint8)
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)


def clip(name, frames, w, h, crf=15):
    w, h = w // 2 * 2, h // 2 * 2
    f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-an", "-c:v", "libx264",
                          "-preset", "medium", "-crf", str(crf), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(P / name)], stdin=subprocess.PIPE)
    for a in frames:
        f.stdin.write(a[:h, :w].tobytes())
    f.stdin.close()
    assert f.wait() == 0, name
    return name


def label(a, t):
    a = np.ascontiguousarray(a)
    cv2.putText(a, t, (13, 27), cv2.FONT_HERSHEY_SIMPLEX, .62, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(a, t, (12, 26), cv2.FONT_HERSHEY_SIMPLEX, .62, (255, 255, 255), 1, cv2.LINE_AA)
    return a


def zoom(a, b, w, h):
    x, y, cw, ch = b
    return cv2.resize(a[y:y + ch, x:x + cw], (w, h), interpolation=cv2.INTER_CUBIC)


def pair(name, b, z, title, side=True):
    w, h = int(b[2] * z), int(b[3] * z)
    ref = label(zoom(I, b, w, h), "painting")
    j = np.hstack if side else np.vstack
    out = [j([ref, label(zoom(a, b, w, h), title)]) for a in V]
    return clip(name, out, out[0].shape[1], out[0].shape[0])


wet = np.isin(lab, [ids[n] for n in list(FALLS) + ["river_strip", "pool"]])
keep = blur(morph(wet, 3), 2)[..., None]
dim = (np.repeat(cv2.cvtColor(I, cv2.COLOR_BGR2GRAY)[..., None], 3, 2) * .22 + 8).astype(np.float32)
big = lambda a: cv2.resize(a, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
BOX = {"right": (1240, 420, 180, 310), "centre": (840, 400, 110, 220), "left": (695, 405, 105, 150), "broken": (800, 495, 75, 110), "far": (540, 358, 80, 80), "cascade": (425, 605, 130, 160)}


def falls_grid():
    out = []
    for a in V:
        L = label(zoom(a, BOX["right"], 522, 900), "large right fall")
        c = label(zoom(a, BOX["centre"], 450, 900), "central fall")
        q = np.vstack([np.hstack([label(zoom(a, BOX[k], 472, 450), t) for k, t in r]) for r in ((("left", "left fall"), ("broken", "broken fall")), (("far", "distant falls"), ("cascade", "cascade")))])
        out.append(np.hstack([L, c, q]))
    return clip("02-all-waterfalls.mp4", out, out[0].shape[1], 900)


def caustics():
    b = (560, 725, 330, 80)
    c = V[:, b[1]:b[1] + b[3], b[0]:b[0] + b[2]].astype(np.float32)
    m = c.mean(0)
    pool = (lab == ids["pool"])[b[1]:b[1] + b[3], b[0]:b[0] + b[2], None]
    out = []
    for k in range(150):
        s = np.clip(np.where(pool, c[k], m + (c[k] - m) * 5), 0, 255).astype(np.uint8)
        out.append(np.vstack([label(cv2.resize(x, (1320, 320), interpolation=cv2.INTER_CUBIC), t) for x, t in ((c[k].astype(np.uint8), "caustics on wet rock, real strength"), (s, "the same, 5x stronger to make it visible"))]))
    return clip("07-caustics.mp4", out, 1320, 640)


def foam_spray():
    out = [np.hstack([label(zoom(a, (440, 672, 90, 60), 900, 600), "cascade foot: spray, foam, rings"), label(zoom(a, (1262, 600, 150, 120), 750, 600), "great fall: spray and mist")]) for a in V]
    return clip("06-foam-and-spray.mp4", out, 1650, 600)


jobs = [lambda: clip("01-complete-water-loop.mp4", (big(a) for a in V), 1920, 1080), falls_grid,
        lambda: clip("08-water-only.mp4", (big((a * keep + dim * (1 - keep)).astype(np.uint8)) for a in V), 1920, 1080),
        lambda: pair("04-pool-reflections.mp4", (150, 695, 760, 200), 2, "moving", False), lambda: pair("05-river-shimmer.mp4", (1250, 418, 175, 34), 8, "moving", False), foam_spray, caustics]
N = {"right": "large-right", "centre": "central", "left": "left", "broken": "broken", "far": "distant", "cascade": "cascade"}
Z = {"right": 3, "centre": 4, "left": 5, "broken": 6, "far": 7, "cascade": 5}
jobs += [lambda k=k: pair(f"03-fall-{N[k]}.mp4", BOX[k], Z[k], "moving") for k in BOX]
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(lambda j: j(), jobs):
        print(r)

# still sheets
S = lambda a, b, z: cv2.resize(a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
rows = []
for k, z in (("right", 1.9), ("centre", 2.7), ("left", 3.9), ("broken", 5.3), ("far", 7.3), ("cascade", 3.65)):
    t = [label(S(I, BOX[k], z), "painting")] + [label(S(V[f - 1], BOX[k], z), f"frame {f}") for f in (1, 11, 76)]
    rows.append(np.hstack([x[:580] for x in t]))
h = [np.hstack([np.pad(r[:min(x.shape[0] for x in p)], ((0, 0), (0, 12), (0, 0))) for r in p]) for p in (rows[:2], rows[2:4], rows[4:])]
w = max(a.shape[1] for a in h)
cv2.imwrite(str(P / "09-waterfall-stills.png"), np.vstack([np.pad(a, ((0, 12), (0, w - a.shape[1]), (0, 0))) for a in h]))
b = (150, 695, 1250, 246)
cv2.imwrite(str(P / "10-pool-stills.png"), np.vstack([label(S(a, b, 1.5), t) for a, t in ((I, "painting"), (V[0], "frame 1"), (V[49], "frame 50"), (V[99], "frame 100"))]))
