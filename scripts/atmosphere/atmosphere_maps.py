"""Phase 7, step 2: pictures that place and colour the air. .venv/bin/python scripts/atmosphere/atmosphere_maps.py   Writes assets/atmosphere/.
air.png       colour of the air at each spot: painted cloud and sky, smeared over the land. Fog can only take colours the painter used.
fog_far.png   R haze on the mountain, G haze on islands and cloud sea, B valley fog          fog_near.png  R mist at the falls, G damp air at the bank
cloud_move.png  how freely clouds may move: R sky (0 on planet, sun, open blue), G front clouds, B cloud sea (0 along cut edges)
rays_*.png    sunlight in the air under the tree: a constant and four whole cycles, from the real volume renders"""
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from atm_config import *

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT, MASKS, LAYERS = ROOT / "assets/atmosphere", ROOT / "assets/masks", ROOT / "assets/layers"
g = lambda a, s, t=None: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s, sigmaY=t or s)
rd = lambda p: cv2.imread(str(p), -1).astype(np.float32) / 65535
layer = lambda n: rd(next(LAYERS.glob(f"[0-9][0-9]_{n}.png")))
u16 = lambda a: np.clip(np.nan_to_num(a) * 65535 + .5, 0, 65535).astype(np.uint16)
step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
yy, xx = np.mgrid[:H, :W].astype(np.float32)


def save(n, *c):
    cv2.imwrite(str(OUT / f"{n}.png"), u16(np.stack(c, -1))[..., ::-1])


def front():
    fs = sorted(LAYERS.glob("[0-9][0-9]_*.png"))
    f = np.zeros((H, W), int)
    for i, p in enumerate(fs):
        f[rd(p)[..., 3] > .5] = i
    return f, {p.stem[3:]: i for i, p in enumerate(fs)}


def places():
    F, I = front()
    P = cv2.imread(str(ROOT / "assets/source/source.png")).astype(np.float32)[..., ::-1] / 255
    lin = P ** 2.2
    is_ = lambda *n: np.isin(F, [I[k] for k in n])
    # colour of the air
    lum = lin @ np.array([.2126, .7152, .0722], np.float32)
    k = (is_("sky", "cloud_mid", "cloud_sea", "cloud_front") * (.15 + step(lum, .15, .5))).astype(np.float32)
    num, den = np.zeros_like(lin), np.zeros((H, W), np.float32)
    for s, w in ((14, 1), (40, .12), (110, .01), (300, .0008)):
        num += w * np.stack([g(lin[..., c] * k, s) for c in range(3)], -1)
        den += w * g(k, s)
    air = num / den[..., None]
    air = np.stack([g(air[..., c], 10) for c in range(3)], -1)
    save("air", *np.moveaxis(np.clip(air, 0, 1) ** (1 / 2.2), -1, 0))
    # far haze: thicker low and towards the valley, never on the peak or the sky above it
    m = g(rd(MASKS / "layer_mountain.png"), 3)
    far = m * step(yy, 170, 330)
    isl = np.clip(g(rd(MASKS / "layer_far_lands.png") + rd(MASKS / "layer_cloud_sea.png"), 9), 0, 1) * step(yy, 235, 400)
    # valley: between the cliffs, below the plateau edge. The castle, the grass and the falls' upper halves stay clear
    cliff = g(is_("plateau", "falls", "cloud_front").astype(np.float32), 16)
    ed = np.interp(np.arange(W), [560, 700, 830, 1100, 1240, 1400, 1520, W], [470, 480, 505, 520, 560, 575, 560, 520])[None]
    val = cliff * step(yy, ed, ed + 150) * step(xx, 560, 720)
    save("fog_far", far, isl, val)
    mist = np.zeros((H, W), np.float32)
    for x, y, a, b, s in ((1352, 668, 92, 56, 1), (906, 574, 46, 30, .75), (770, 505, 44, 25, .6)):       # a little downwind of each landing
        e = np.exp(-(((xx - x) / a) ** 2 + ((yy - y) / b) ** 2))
        mist = np.maximum(mist, s * e)
    bank = g(is_("bank", "cascade").astype(np.float32), 5) * step(yy, 545, 625) * step(xx, 190, 360) * step(-yy, -705, -660)
    save("fog_near", mist, bank, bank * 0)
    # sky: move cloud, hold planet, sun and the blue between
    mv = np.clip(g(rd(MASKS / "motion_sky_clouds.png"), 9), 0, 1)
    pl = cv2.dilate(rd(MASKS / "fixed_planet.png"), np.ones((25, 25)))
    r = np.hypot(xx - SUN[0], yy - SUN[1])
    mv *= (1 - np.clip(g(pl, 9), 0, 1)) * step(r, 45, 170)
    # cloud layers were cut out along cliffs and falls; there the cloud is held, or its drift would smear the stone
    far_ = lambda lines: step(cv2.distanceTransform(1 - cv2.polylines(np.zeros((H, W), np.uint8), [np.int32(l) for l in lines], False, 1, 3), cv2.DIST_L2, 5), 9, 42)
    fr = far_([[(772, 497), (800, 506), (822, 556), (870, 562), (906, 540)], [(1255, 696), (1300, 688), (1372, 680), (1376, 735), (1400, 800), (1445, 802)]])
    fall = cv2.dilate((F == I["falls"]).astype(np.uint8), np.ones((5, 5)))
    se = step(cv2.distanceTransform(1 - fall, cv2.DIST_L2, 5), 6, 40)
    # soft edges of still layers hold exaggerated colours that are only right while the clouds around them rest: hold them there too
    src = cv2.imread(str(ROOT / "assets/source/source.png")).astype(np.float32) / 255

    def free(n):
        l = layer(n)
        cut = (l[..., 3] > .01) & (l[..., 3] < .995) & (np.abs(l[..., :3] - src).max(-1) > .06)
        return step(cv2.distanceTransform(1 - cut.astype(np.uint8), cv2.DIST_L2, 5), 4, 34)

    isle, cliff_ = free("far_lands"), free("plateau")
    save("cloud_move", mv * isle, fr * cliff_, se * isle * cliff_)
    return P


def rays():
    src = OUT / "passes"
    fr = np.arange(1, 150, 2)
    with ThreadPoolExecutor(6) as ex:
        A = np.stack(list(ex.map(lambda f: np.nan_to_num(np.load(src / f"air_{f:04d}.npy").astype(np.float32)), fr)))
    h, w = A.shape[1:]
    open_ = np.nan_to_num(np.load(src / "open.npy").astype(np.float32))
    T = A / np.maximum(open_, 1e-4)                             # how much of the open sunlight reaches the air along each line of sight
    # only the structure is added: the painting already glows around the sun
    y, x = np.mgrid[:h, :w].astype(np.float32) * 2
    r = np.hypot(x - SUN[0], y - SUN[1])
    m = T.mean(0)
    base = g(m, 34)
    place = np.exp(-(r / RAYS["reach"]) ** 2) * step(r, 25, 95) * (1 - step(y, *RAYS["floor"])) * step(y, SUN[1] - 95, SUN[1] + 25)
    paint = cv2.imread(str(ROOT / "assets/source/source.png")).max(-1)[::2, ::2].astype(np.float32) / 255
    place *= 1 - .92 * step(g(cv2.dilate(paint, np.ones((5, 5))), 3)[:h, :w], .74, .97)        # air in front of something nearly white cannot make it brighter
    glow = lambda t: np.maximum(t - base + .035, 0) * place
    S = np.stack([glow(t) for t in T])
    ph = 2 * np.pi * np.outer((1, 2, 3, 4), (fr - 1) / 150)
    b = np.concatenate([np.cos(ph), np.sin(ph)]) * 2 / len(fr)
    C = np.einsum("kf,fyx->kyx", b, S)
    mean = S.mean(0)
    k = 1 / np.percentile(mean, 99.8)
    swing = np.sqrt((C ** 2).sum(0) * 2)
    lim = np.minimum(1, .10 * np.maximum(mean, 0) / np.maximum(swing / 2, 1e-9))     # each ray swells by a tenth at most
    C *= g(lim, 2) * k
    up = lambda a: cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    mean = np.maximum(up(mean * k), 0) / 2
    save("rays_0", mean, mean, mean)
    E = [.5 + 2 * up(c) for c in C]
    save("rays_a", *E[0:3])
    save("rays_b", *E[3:6])
    save("rays_c", E[6], E[7], E[7])
    np.save(src / "through.npy", m.astype(np.float16))
    print(f"RAYS largest swing before the limit {np.percentile((swing / np.maximum(mean[::2, ::2] * 2 / k, 1e-4))[mean[::2, ::2] > .1], 99):.2f} of a ray's own strength")


def turbulence(n=1024, cells=8, seed=20251225):
    """Seamless turbulence pictures, 8 cells across. Computing 4D noise in the shaders needed over 6 GB just to compile them."""
    rng = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * n
    for name, roll, top in (("billow", 1.75, 90), ("swirl", 3.2, 24)):
        ch = []
        for _ in range(3):
            a = (f > 0) * np.maximum(f / cells, .8) ** -roll * (f > 3) * np.exp(-(f / top) ** 2)
            q = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * a).real
            ch.append(np.clip(.5 + .16 * q / q.std(), 0, 1))
        save(name, *ch)


if __name__ == "__main__":
    turbulence()
    places()
    if "places" not in sys.argv:
        rays()
