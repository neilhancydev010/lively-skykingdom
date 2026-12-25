"""Light maps for the cinematic stage. .venv/bin/python scripts/cinema_final/cinema_maps.py    Reads the painting's layers and the Phase 8 frames.
gain.npy, haze.npy      still, full size: how much sun each place gets; how much air lies in front of it
light_NNN, shaft_NNN    moving, quarter size and smooth: passing cloud light; sun shafts, measured from the moving leaves and cloud gaps themselves"""
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/cinema_final")]
from cinema_config import *

cv2.setNumThreads(2)
OUT, FR = ROOT / "assets/cinema_final", ROOT / "renders/preview/phase08/frames"
LW = np.array([.2126, .7152, .0722], np.float32)
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
step = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1)).astype(np.float32)
frame = lambda f: lin(cv2.imread(str(FR / f"{f:04d}.png"), -1)[..., 2::-1].astype(np.float32) / 65535)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def families():
    """What is seen where: cover of each family after everything nearer is drawn over it; and distance."""
    left, m, dist = np.ones((H, W), np.float32), {}, np.zeros((H, W), np.float32)
    for n, d, k in reversed(LAYERS):
        a = cv2.imread(str(ROOT / f"assets/layers/{n}.png"), -1)[..., 3].astype(np.float32) / 65535
        m[k] = m.get(k, 0) + a * left
        dist += a * left * d
        left = left * (1 - a)
    m["sky"] += left
    return m, dist + left * 3000


def field():
    """Passing cloud: waves that travel with the wind, each a whole number of turns in five seconds. Zero mean, about -1 to 1.
    Different lengths travel at different speeds, so the pattern keeps changing as it crosses the land."""
    rng, w = np.random.default_rng(77), []
    for n, lam in ((1, 900), (1, 640), (1, 470), (2, 1150), (2, 820), (1, 1500), (0, 700), (0, 460)):
        an = rng.normal(0, .5)
        w.append((n, 2 * np.pi / lam * np.cos(an), 2 * np.pi / lam * np.sin(an) * 2.1, rng.uniform(0, 6.28), (lam / 900) ** .5 * (.6 if n == 2 else 1)))
    x, y = np.meshgrid((np.arange(W // 4) + .5) * 4, (np.arange(H // 4 + 1) + .5) * H / (H // 4 + 1))
    k = np.sqrt(sum(a * a for *_, a in w) / 2)
    return lambda f: sum(a * np.cos(kx * x + ky * y - 2 * np.pi * n * (f - 1) / N + p) for n, kx, ky, p, a in w).astype(np.float32) / k / 1.6


def sweep(src, reach):
    """Carry light outward from the sun: each pass doubles the length, so the shaft is smooth."""
    h, w = src.shape
    sx, sy = SUN[0] / 4, SUN[1] / 4
    s, a = src, 1 / (1 + 1.2 / 60)
    total = np.log(reach / 4 / 25)
    done = np.log(1 / a)
    while done < total:
        M = np.float32([[a, 0, sx * (1 - a)], [0, a, sy * (1 - a)]])
        s = .5 * (s + cv2.warpAffine(s, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE))
        done += np.log(1 / a)
        a = a * a
    return s


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    M, dist = families()
    src = lin(cv2.imread(str(ROOT / "assets/source/source.png"))[..., ::-1].astype(np.float32) / 255)
    y = src @ LW
    r = np.hypot(XX - SUN[0], YY - SUN[1])
    spot = lambda cx, cy, rx, ry: np.exp(-(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)).astype(np.float32)
    g = np.ones((H, W, 3), np.float32)
    warm, cool = np.float32(WARM) / np.float32(WARM).max(), np.float32(COOL)
    tint = lambda k, c: 1 + k[..., None] * np.float32(c)
    stone, land = M["castle"], M["plateau"]
    # lit faces: where the painter already put sun, there is more of it; the shaded side stays, so form gains depth
    loc = np.log(np.maximum(y, 1e-4) / np.maximum(blur(y, 22), 1e-4))
    face = step(loc, .05, .9)
    g *= tint(blur(stone * face, 1.0) * .62 * spot(1090, 300, 420, 260), (1.0, .72, .30))
    g *= tint(blur(land * face, 1.2) * .60 * spot(1180, 420, 600, 220), (1.0, .82, .22))
    g *= tint(blur((M["bank"] + M["ruins"]) * face, 1.4) * .55 * np.exp(-r / 620), (1.0, .72, .28))
    # clouds: more roundness from their own large forms, tops turned to the sun warmer, undersides cooler
    c = np.clip(M["cloud"] + M["sky"] * step(y, .20, .45), 0, 1)
    form = blur(y, 5) - blur(y, 46)
    g *= tint(blur(c, 2) * np.clip(form * 1.5, -.20, .14), (1.0, .96, .90))
    top = np.clip((blur(y, 9) - cv2.warpAffine(blur(y, 9), np.float32([[1, 0, 10], [0, 1, 8]]), (W, H), borderMode=cv2.BORDER_REPLICATE)) * 1.4, -.10, .12)
    g *= tint(blur(c, 2) * top * step(XX, 500, 900), (1.0, .82, .60))
    # the bright sky round the sun keeps its cloud shapes: held back, and richer in gold
    hot = blur((M["sky"] + M["cloud"]) * step(y, .42, .80) * (1 - step(blur(y, 2), .74, .97)), 1.5) * np.exp(-(r / 520) ** 2)
    g *= tint(-hot * .22, (.50, .85, 1.15))
    g *= tint(hot * np.clip((y - blur(y, 16)) * 1.6, -.22, .16), (1.0, 1.0, 1.0))
    # blue sky a little deeper away from the sun
    blue = M["sky"] * step(src[..., 2] - src[..., 0], .08, .30)
    g *= tint(-blur(blue, 3) * .16 * step(r, 350, 1000), (1.0, .72, .34))
    # falls glow, the great one most
    g *= tint(blur(M["falls"], 1.5) * (.16 + .20 * step(YY, 470, 660)), (1.0, .97, .90))
    g *= tint(blur(M["cascade"], 1.2) * .16, (.95, 1.0, 1.0))
    # framing by the scene's own shade: under the tree, in the near bank, in the lower corners
    edge = 1 - .10 * step(np.hypot((XX - 930) / 1000, (YY - 400) / 640), .72, 1.25)
    near = np.clip(M["bank"] + M["flowers"] + M["ruins"] + M["limbs"], 0, 1)
    g *= edge[..., None] * (1 - .03 * blur(near, 6) * step(r, 260, 800))[..., None]
    # air: taken away in front of the plateau, given back, cool, only to what is truly far. negative means clearer
    haze = np.zeros((H, W, 3), np.float32)
    mid = blur(M["plateau"] + M["castle"], 1.2)
    haze -= (mid * .006)[..., None] * np.float32((.75, .95, 1.25))
    far = blur(M["mountain"], 1.5) * step(YY, 180, 400) * .010
    haze += far[..., None] * cool
    haze -= (blur(M["islands"], 1.2) * .016)[..., None] * np.float32((.9, 1, 1.1))
    # where the accepted rays are: round the sun, and along every ray of Phase 7
    ray = cv2.imread(str(ROOT / "assets/atmosphere/rays_0.png"), -1)                       # the average ray picture
    ray = (ray if ray.ndim == 2 else ray[..., 2]).astype(np.float32) / 65535 * 2
    ray = blur(ray, 16)
    k1 = np.exp(-(((XX - SUN[0]) / RAYS_KEPT["sun"][0]) ** 2 + ((YY - SUN[1]) / RAYS_KEPT["sun"][1]) ** 2) ** 1.4)
    k2 = step(ray / ray.max(), .02, RAYS_KEPT["full"] * 4)
    keep = blur(1 - (1 - k1) * (1 - k2), 14) * RAYS_KEPT["most"]
    np.save(OUT / "keep.npy", keep.astype(np.float16))
    print("MAPS rays max", ray.max(), "kept share of the picture %.3f" % keep.mean())
    np.save(OUT / "gain.npy", g.astype(np.float16))
    np.save(OUT / "haze.npy", haze.astype(np.float16))
    small = lambda a: cv2.resize(a, (W // 4, H // 4 + 1), interpolation=cv2.INTER_AREA)
    # what each pixel's air can scatter: far things have more air in front; near dark plants keep their black
    air = small(blur(1 - np.exp(-dist / SHAFT["clear"]), 3)) * .84 + .16
    open_ = small(np.clip(M["sky"] + M["cloud"] + M["islands"] + M["mountain"], 0, 1))
    np.save(OUT / "masks.npy", np.stack([np.clip(blur(k, 1.0), 0, 1) for k in (M["pool"], M["falls"], M["leaves"], M["flowers"], M["cloud"] + M["sky"], M["cascade"])]).astype(np.float16))
    F = field()
    rr = small(r)
    ang = np.arctan2(small(YY) - SUN[1], small(XX) - SUN[0])
    down = step(np.sin(ang), -.15, .35)
    landm = small(np.clip(1 - M["sky"] - M["cloud"], 0, 1))
    mist = small(np.clip(np.exp(-(((XX - 1335) / 150) ** 2 + ((YY - 700) / 95) ** 2)) + .55 * np.exp(-(((XX - 890) / 90) ** 2 + ((YY - 590) / 60) ** 2)) + .5 * np.exp(-(((XX - 745) / 90) ** 2 + ((YY - 560) / 70) ** 2)), 0, 1)) * step(1 - near.min() + small(1 - near), 1.2, 1.9)

    # long beams: the light let through in each direction from the sun, read from the frames, eased over time, compared with its neighbours
    th = np.radians(np.arange(-60, 200, .5)).astype(np.float32)
    rad = np.arange(24, 210, 2, np.float32)
    mx, my = SUN[0] + np.cos(th)[:, None] * rad, SUN[1] + np.sin(th)[:, None] * rad
    with ThreadPoolExecutor(4) as ex:
        G = np.stack(list(ex.map(lambda f: (cv2.remap(blur(np.ascontiguousarray(frame(f)[:400, :520] @ LW), 1.5), mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR) * np.exp(-rad / 110)).sum(1), range(1, N + 1))))
    k = np.exp(-.5 * (np.minimum(np.arange(N), N - np.arange(N)) / 7) ** 2)
    G = np.real(np.fft.ifft(np.fft.fft(G, axis=0) * np.fft.fft(k / k.sum())[:, None], axis=0)).astype(np.float32)
    sm = lambda a, s: cv2.GaussianBlur(a, (0, 0), sigmaX=s, sigmaY=.01, borderType=cv2.BORDER_REFLECT)
    G = sm(G, 3.4) - sm(G, 22)
    G = np.tanh(G / (1.5 * G.std()))
    reach = (1 - np.exp(-(rr / 190) ** 2)) * np.exp(-(rr / 1150) ** 2) * step(np.sin(ang), -.02, .16)
    spread = (np.degrees(ang) + 60) / .5

    def one(f):
        q = small(frame(f)) @ LW
        p = F(f)
        s1 = step(q, .42, .95) * np.exp(-(rr / 105) ** 2)                      # sun and bright sky seen through moving leaves
        a = sweep(s1, SHAFT["reach"])
        a = np.maximum(a - .80 * blur(a, 11), 0) * np.exp(-rr / 230) * (1 - np.exp(-(rr / 60) ** 2))
        b = cv2.remap(G[f - 1:f], spread.astype(np.float32), np.zeros_like(rr), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        e = 1 + FIELD["shaft"] * p
        sh = blur(SHAFT["canopy"] * a * (.45 + .55 * air) * e, .8)
        be = blur(b * reach * air * e, 1.2)
        li = 1 + p * (FIELD["land"] * landm + FIELD["cloud"] * (1 - landm))
        mi = mist * (1 + FIELD["mist"] * p)
        return np.stack([li, sh, mi, be], -1)
    with ThreadPoolExecutor(4) as ex:
        A = np.stack(list(ex.map(one, range(1, N + 1)))).astype(np.float32)
    # touch-up: the passing cloud keeps its pattern, but the whole picture no longer breathes. balance.npy: scripts/cinema_final/balance.py
    if (OUT / "balance.npy").exists():
        A[..., 0] *= np.load(OUT / "balance.npy")[:, None, None]
    np.save(OUT / "moving.npy", A.astype(np.float16))
    print("MAPS moving", A.shape, "beam %.2f..%.2f" % (A[..., 3].min(), A[..., 3].max()), "light %.3f..%.3f" % (A[..., 0].min(), A[..., 0].max()), "shaft max %.3f mean %.4f" % (A[..., 1].max(), A[..., 1].mean()))
    s = np.abs(np.roll(A, -1, 0) - A).mean((1, 2))
    print("MAPS loop step / largest ordinary", (s[-1] / s[:-1].max(0)).round(2))
