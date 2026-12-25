"""Phase 6 review clips and stills. Run: .venv/bin/python scripts/lighting/lighting_previews.py"""
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib"))
from clips import *

P, Q = ROOT / "renders/preview/phase06", ROOT / "assets/lighting/passes"
V = load(P / "frames")
off = cv2.imread(str(P / "parts/off.png"), -1)[..., :3] / 257
fin = lambda a: np.nan_to_num(a.astype(np.float32))
tone = lambda a, s=1.0: (np.clip(a * s, 0, 1) ** .4545 * 255).astype(np.uint8)[..., ::-1]
one = lambda n: {k: fin(v) for k, v in np.load(Q / f"single/{n}_0040.npz").items()}
sun, sky = one("sun"), one("sky")


def seq(k, f):
    d = np.load(Q / f"seq/sun_{f:04d}.npz")
    return fin(d[k]), fin(d["Cover"])


sh40 = np.maximum(seq("Shadow", 39)[0], .1)


def light_only():
    for f in range(1, 150, 2):
        s, c = seq("Shadow", f)
        o = seq("Ambient_Occlusion", f)[0]
        g = np.minimum(sun["Diffuse_Direct"] / sh40 * s, 2) * .75 + sky["Diffuse_Direct"] * o * .5
        a = label(full(tone(g)), "sun and sky on the hidden shapes, painting removed")
        yield a
        yield a


def shadow_only():
    b = (0, 0, 860, 484)
    for f in range(1, 150, 2):
        s = (seq("Shadow", f)[0].repeat(3, 2) * 255).astype(np.uint8)
        a = np.hstack([label(crop(s, (0, 0, 780, 440), 960, 540), "sunlight reaching each spot: tree and ruins"), label(crop(s, (600, 600, 460, 259), 960, 540), "shrub and pool rim")])
        yield a
        yield a


def foliage():
    rd = lambda n, f: cv2.imread(str(P / f"{n}/{f:04d}.png"), -1)[..., :3].astype(np.float32) / 257
    df = [rd("frames", f) - rd("nolight", f) for f in range(1, 151, 2)]
    for k in range(150):
        d = np.clip(df[k // 2] * 6 + 127, 0, 255).astype(np.uint8)
        r = []
        for b in ((430, 20, 340, 170), (640, 610, 300, 150)):
            r.append(np.hstack([label(crop(V[k], b, 960, 480), "delivered"), label(crop(d, b, 960, 480), "light added by Phase 6, x6")]))
        yield np.vstack(r)


def stills():
    g = [("sun", tone(sun["Diffuse_Direct"], .7), "sunlight, direct"), ("sky", tone(sky["Diffuse_Direct"], .7), "sky light, direct"), ("shadow", (sun["Shadow"] * 255).astype(np.uint8), "shadow"),
         ("ao", (sun["Ambient_Occlusion"] * 255).astype(np.uint8), "ambient occlusion")]
    fx, mv = cv2.imread(str(ROOT / "assets/lighting/fixed.png"), -1) / 65535 - .5, np.load(ROOT / "assets/lighting/rest.npz")["swing"].astype(np.float32)
    g += [("fixed", np.clip(127 + fx / 4 * 1200, 0, 255).astype(np.uint8), "fixed light added to the painting, x5"), ("move", np.clip(mv * 1500, 0, 255).astype(np.uint8)[..., None].repeat(3, 2), "where shade moves")]
    cv2.imwrite(str(P / "passes.png"), np.vstack([np.hstack([label(half(a), t) for _, a, t in g[i:i + 2]]) for i in (0, 2, 4)]))
    cv2.imwrite(str(P / "03-ambient-occlusion.png"), label(full(g[3][1]), "ambient occlusion on the hidden shapes"))
    o = one("off")["Combined"]
    rows = []
    for n, t in (("off", "no bounce"), ("fast", "fast GI (screen-space scan): chosen"), ("screen", "screen-space ray tracing + probes"), ("cycles", "Cycles path tracing, reference")):
        a = one(n)["Combined"]
        a = cv2.resize(a, (1672, 941)) if a.shape[0] != 941 else a
        rows.append(np.hstack([label(half(tone(a, 1.2)), t), label(half(np.clip((a - o) * 700 + 127, 0, 255).astype(np.uint8)[..., ::-1]), "difference from no bounce")]))
    cv2.imwrite(str(P / "04-bounce-light-comparison.png"), np.vstack(rows))
    r = []
    for n, t in (("fast", "fast GI"), ("screen", "screen-space ray tracing"), ("cycles", "Cycles reference")):
        a = one(n)["Combined"]
        a = cv2.resize(a, (1672, 941)) if a.shape[0] != 941 else a
        r.append(np.vstack([label(crop(tone(a, 1.2), b, 640, 360), t) for b in ((180, 640, 480, 270), (720, 410, 320, 180))]))
    cv2.imwrite(str(P / "05-ray-tracing-comparison.png"), np.hstack(r))
    a, b = off, V[39]
    r = [np.hstack([label(crop(np.clip(x, 0, 255).astype(np.uint8), q, 960, 540), t) for x, t in ((a, "Phase 5"), (b, "Phase 6"))]) for q in ((0, 480, 480, 270), (0, 190, 320, 180), (580, 610, 480, 270))]
    cv2.imwrite(str(P / "08-before-and-after.png"), np.vstack(r))
    return "stills"


if __name__ == "__main__":
    J = [("01-sun-and-sky-only.mp4", light_only), ("02-shadow-only.mp4", shadow_only), ("06-moving-leaf-shadows.mp4", foliage), ("07-complete-lighting.mp4", lambda: (full(a) for a in V))]
    with ThreadPoolExecutor(3) as ex:
        w = [ex.submit(clip, P / n, f()) for n, f in J] + [ex.submit(stills)]
        for x in w:
            print(x.result())
