"""Phase 7 review clips and stills. Run: .venv/bin/python scripts/atmosphere/atmosphere_previews.py"""
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lib"), str(ROOT / "scripts/atmosphere")]
from clips import *

P = ROOT / "renders/preview/phase07"
V = load(P / "frames")
O = load(P / "off", 150, 2)
src = cv2.imread(str(ROOT / "assets/source/source.png"))


def diff(folder, b=None, k=5):
    """Light added by one system, enlarged k times, from 16-bit frames."""
    rd = lambda n, f: cv2.imread(str(P / f"{n}/{f:04d}.png"), -1)[..., :3].astype(np.float32) / 257
    for f in range(1, 151, 2):
        d = rd(folder, f) - rd("off", f)
        d = d if b is None else d[b[1]:b[1] + b[3], b[0]:b[0] + b[2]]
        yield np.clip(d * k + 127, 0, 255).astype(np.uint8)


def pair(b, w, h, ta, tb, folder=None, k=5):
    g = diff(folder, b, k) if folder else None
    for i in range(150):
        if i % 2 == 0:
            right = cv2.resize(next(g), (w, h), interpolation=cv2.INTER_CUBIC) if g else crop(O[i // 2], b, w, h)
        yield np.hstack([label(crop(V[i], b, w, h), ta), label(right, tb)])


def clouds():
    a, b = (1200, 0, 472, 300), (880, 520, 472, 300)
    m = [cv2.GaussianBlur(V[..., c].mean(0), (0, 0), 1) for c in range(3)]
    for v in V:
        yield np.hstack([label(crop(v, a, 944, 600), "sky, 2x"), label(crop(v, b, 944, 600), "valley, 2x")])


def quick():
    """The loop three times faster than life is not possible in one loop, so the change against the loop average is shown instead."""
    m = V[::5].astype(np.float32).mean(0)
    for v in V:
        yield label(cv2.resize(np.clip((v - m) * 3 + 127, 0, 255).astype(np.uint8), (1280, 720), interpolation=cv2.INTER_AREA), "all movement in the picture, x3: grey means still")


def stills():
    f = lambda a, t: label(half(a), t)
    cv2.imwrite(str(P / "first-middle-end.png"), np.vstack([np.hstack([f(V[0], "frame 1"), f(V[75], "frame 76, mid-loop")]), np.hstack([f(V[149], "frame 150"), f(src, "original painting")])]))
    last = cv2.imread(str(P / "frames/0151.png"), -1)[..., :3].astype(np.float32)
    one = cv2.imread(str(P / "frames/0001.png"), -1)[..., :3].astype(np.float32)
    prev = cv2.imread(str(P / "frames/0150.png"), -1)[..., :3].astype(np.float32)
    d = lambda a, b: np.clip(np.abs(a - b) / 257 * 20, 0, 255).astype(np.uint8)
    cv2.imwrite(str(P / "loop-end-check.png"), np.vstack([np.hstack([f(V[149], "frame 150"), f(V[0], "frame 1, which follows it")]), np.hstack([f(d(prev, one), "150 to 1, x20: one ordinary step"), f(d(last, one), "151 against 1, x20: must be black")])]))
    cv2.imwrite(str(P / "08-before-and-after.png"), np.vstack([np.hstack([label(crop(x, b, 960, 540), t) for x, t in ((O[37], "Phase 6"), (V[74], "Phase 7"))]) for b in ((0, 60, 640, 360), (680, 380, 800, 450), (900, 90, 772, 434))]))
    names = [("Haze", "distance haze"), ("Fog", "valley fog"), ("Mist", "mist at the falls"), ("Rays", "sunrays"), ("Clouds", "cloud drift"), ("Cloud_Shade", "cloud shade on land"), ("Cloud_Light", "sun on clouds"), ("Motes", "pollen")]
    r = lambda n: cv2.imread(str(P / f"parts/{n}.png"), -1)[..., :3].astype(np.float32) / 257
    o = r("off")
    t = [f(np.clip((r("only_" + n) - o) * 6 + 127, 0, 255).astype(np.uint8), s + ", alone, x6") for n, s in names]
    cv2.imwrite(str(P / "systems.png"), np.vstack([np.hstack(t[i:i + 2]) for i in (0, 2, 4, 6)]))
    air = np.load(ROOT / "assets/atmosphere/passes/air_0041.npy").astype(np.float32)
    thr = np.load(ROOT / "assets/atmosphere/passes/through.npy").astype(np.float32)
    im = lambda a: cv2.resize((np.clip(a, 0, 1) * 255).astype(np.uint8), (960, 540))[..., None].repeat(3, 2)
    cv2.imwrite(str(P / "rays-source.png"), np.hstack([label(im((air / np.percentile(air, 99.5)) ** .45), "EEVEE volume lit through the moving leaves"), label(im(thr), "share of sunlight that gets through")]))
    return "stills"


if __name__ == "__main__":
    J = [("01-distance-and-depth.mp4", lambda: pair((560, 170, 1112, 420), 960, 362, "delivered", "Phase 6, without air")),
         ("02-sunrays.mp4", lambda: pair((0, 60, 640, 540), 948, 800, "delivered", "rays alone, x5", "rays")),
         ("03-fog-layers.mp4", lambda: pair((640, 380, 1032, 560), 960, 520, "delivered", "haze, fog and mist alone, x5", "air")),
         ("04-cloud-movement.mp4", clouds),
         ("05-clouds-and-light.mp4", lambda: pair((760, 120, 912, 520), 960, 548, "delivered", "cloud shade and sun on clouds alone, x10", "shade", 10)),
         ("06-waterfall-mist.mp4", lambda: pair((1200, 420, 360, 340), 847, 800, "delivered", "Phase 6")),
         ("07-everything-that-moves.mp4", quick), ("09-complete-atmosphere.mp4", lambda: (full(a) for a in V))]
    with ThreadPoolExecutor(3) as ex:
        w = [ex.submit(lambda n=n, g=g: clip(P / n, g())) for n, g in J] + [ex.submit(stills)]
        for x in w:
            print(x.result())
