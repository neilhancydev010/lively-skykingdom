"""Phase 4, step 1: flow maps and moving-water textures. Run: .venv/bin/python scripts/water/flow_map_system.py
Reads the accepted masks and source; writes only to assets/water/. One set of maps per water body:

flow_*    R,G direction (0.5 = still, G up = down the picture)  B speed (px/s / 250)  A phase offset, constant along a streamline
coords_*  R place across the fall  G time since the lip / 5 s  B how much this pixel is moving water  A how far down (0..1)
base_*    the painting smoothed along the flow: the part of the fall that stands still (light, colour, main strands)
detail_*  the painting divided by its base: the texture that travels
stream_*  water in (place across, time) space, periodic over 5 s:  R plumes  G strands  B whitewater  A slow wander
slope_*   slope of the plumes, for highlights
"""
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
from config import *
from phase01_common import MASKS, LAYERS, ROOT, blur, cv2, fill, load16, lum, morph, np, poly, save16, save8, smooth, source, to_lin, to_srgb

OUT = ROOT / "assets/water"
OUT.mkdir(exist_ok=True)
I = source()
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
META = {}


def rgba(path, *ch):
    save16(path, np.dstack(ch))


def shaped(rng, shape, su, st):
    """Smooth random field, zero mean, unit variance, periodic both ways. su, st: feature size in texels."""
    n, m = shape
    f = np.fft.fft2(rng.standard_normal(shape))
    ky, kx = np.fft.fftfreq(n)[:, None], np.fft.fftfreq(m)[None]
    a = np.fft.ifft2(f * np.exp(-2 * np.pi ** 2 * ((kx * su) ** 2 + (ky * st) ** 2))).real
    return ((a - a.mean()) / a.std()).astype(np.float32)


def plumes(rng, shape, sizes, density):
    """Falling clumps: a firm leading edge below and a long torn tail behind it."""
    n, m = shape
    out = np.zeros(shape)
    t = np.arange(n)[:, None]
    u = (np.arange(m)[None] + m / 2) % m - m / 2
    for su, st, w in sizes:
        hits = (rng.random(shape) < density / (su * st)) * rng.uniform(.4, 1, shape)
        back = (n - t) % n                                    # distance behind the head
        ahead = np.minimum(t, n - t)
        k = np.where(t > n / 2, np.exp(-back / st), 0) + np.where(t <= n / 2, np.exp(-(ahead / (.12 * st + 1)) ** 2), 0)
        wide = su * (.55 + .8 * np.where(t > n / 2, np.minimum(back / st, 2), 0))
        k = k * np.exp(-(u / wide) ** 2)
        a = np.fft.ifft2(np.fft.fft2(hits) * np.fft.fft2(k)).real
        out += w * (a - a.mean()) / a.std()
    return ((out - out.mean()) / out.std()).astype(np.float32)


def warp(a, du):
    n, m = a.shape
    y, x = np.mgrid[0:n, 0:m].astype(np.float32)
    return cv2.remap(np.hstack([a, a, a]), x + m + du.astype(np.float32), y, cv2.INTER_LINEAR)


def stream(name, seed, width_px, size, strand, foot_speed, length):
    """The travelling texture. Columns: 0.5 px. Rows: chosen so that one row is about half a pixel at the foot."""
    rng = np.random.default_rng(seed)
    m = int(np.clip(width_px * 2, 64, 512))
    n = int(np.clip(foot_speed * LOOP * 1.6, 512, 2048))
    px, s = m / width_px, n / LOOP * length
    k = size
    p = plumes(rng, (n, m), [(6 * k * px, .34 * s, .8), (2.6 * k * px, .19 * s, .9), (1.3 * k * px + .3 * px, .10 * s, .8)], .55)
    g = shaped(rng, (n, m), strand * .55 * px, .16 * s) + .7 * shaped(rng, (n, m), strand * 1.2 * px, .42 * s)
    wander = shaped(rng, (n, m), 9 * k * px + 1, .42 * n / LOOP * max(length, .6))
    p, g = warp(p, wander * 1.6 * k * px), warp(g, wander * 1.6 * k * px)
    f = plumes(rng, (n, m), [(1.8 * k * px, .13 * s, 1), (.8 * k * px + .3 * px, .07 * s, 1)], .30) + .8 * p + .3 * shaped(rng, (n, m), 1.2 * px, .03 * s)
    f = (f - f.mean()) / f.std()
    foam = smooth(warp(f, wander * k * px), .9, 2.6)
    norm = lambda a: .5 + (a - a.mean()) / a.std() / 8
    up = lambda a: a[::-1]                                    # row 0 is the top of a picture, but v counts upwards
    rgba(OUT / f"stream_{name}.png", up(norm(p)), up(norm(g)), up(foam), up(norm(wander)))
    q = cv2.GaussianBlur(np.tile(p, (3, 3)), (0, 0), 1.2 * px)[n:2 * n, m:2 * m]
    du = np.gradient(q, axis=1)
    dt = np.gradient(q, axis=0)
    c = lambda a: .5 + np.clip(a / np.percentile(np.abs(a), 99), -1, 1) / 2
    rgba(OUT / f"slope_{name}.png", up(c(du)), up(c(dt)), np.zeros((n, m)))
    return dict(size=[m, n], foam=float(foam.mean()))


def edges(m, order):
    rows = np.where(m.any(1))[0]
    rows = rows[:int(len(rows) * .90)]                        # the slanted foot of an outline is cloud, not the water's edge
    l = np.array([np.where(m[y])[0].min() for y in rows], np.float32)
    r = np.array([np.where(m[y])[0].max() + 1 for y in rows], np.float32)
    return rows, np.poly1d(np.polyfit(rows, l, order)), np.poly1d(np.polyfit(rows, r, order))


def main():
    view = np.ascontiguousarray((I * 150).astype(np.uint8))
    wet = np.zeros((H, W), np.float32)
    for name, c in FALLS.items():
        m = lab == ids[name]
        rows, L, R = edges(m, 1 if name in ("fall_left", "fall_broken") else 3 if name == "fall_right" else 2)
        if name == "fall_far":                                    # several thin falls side by side: straight down
            L, R = np.poly1d([0., 553.]), np.poly1d([0., 605.])
        y0, y1 = rows[0], np.where(m.any(1))[0][-1] + 1
        xs = np.where(m.any(0))[0]
        X0, X1, Y0, Y1 = (int(v) for v in (max(xs[0] - 6, 0), min(xs[-1] + 7, W), y0 - 6, y1 + 6))
        box = np.s_[Y0:Y1, X0:X1]
        gx, gy, mm = xx[box], yy[box], m[box]
        l, r = L(gy), R(gy)
        u = np.clip((gx + .5 - l) / (r - l), -.05, 1.05)
        s = np.clip((gy - y0) / (y1 - y0), 0, 1.03)
        a = c["start"]                                            # s = a t + (1 - a) t^2 : steady start plus gravity
        tn = (-a + np.sqrt(a * a + 4 * (1 - a) * s)) / (2 * (1 - a))
        drop = y1 - y0
        speed = (a + 2 * (1 - a) * tn) * drop / c["seconds"]
        slope = (1 - u) * np.polyder(L)(gy) + u * np.polyder(R)(gy)
        ln = np.hypot(slope, 1)
        # which pixels are really water: the outlines of some falls include rock
        P = I[box]
        if c["water"]:
            v = blur(P @ np.array([.15, .45, .40], np.float32), .9)
            w = smooth(v, *c["water"])
            if name == "cascade":
                w = np.maximum(w, .85 * smooth(blur(P[..., 2] - P[..., 0], 1.2), .035, .09) * smooth(v, .07, .13))
            w = np.clip(blur(w, .8), 0, 1)
        else:
            w = np.ones_like(u)
        if name == "fall_right":                              # the accepted outline covers a few pixels of rock at its foot
            rock = poly([(1376, 700), (1377, 688), (1382, 682), (1384, 668), (1386, 655), (1400, 655), (1400, 720), (1370, 720)])[box]
            w = w * (1 - np.clip(blur(morph(rock, 1), 1.0), 0, 1))
        inside = cv2.distanceTransform(mm.astype(np.uint8), cv2.DIST_L2, 5)
        edge = smooth(inside, 0, min(3.5, .22 * float((r - l).mean())))       # quiet at the outline, so the silhouette cannot move
        lip = smooth(gy - y0, 0, max(4, .035 * drop))
        foot = 1 if name == "cascade" else 1 - .85 * smooth(s, .86, 1.0)       # painted cloud and mist cover the foot of the great falls
        move = np.clip(w * edge * lip * foot, 0, 1) * mm
        # still part: painting smoothed along the streamlines, using water pixels only
        wid = int(round(float((r - l).mean()) * 2))
        uu, sy = np.meshgrid((np.arange(wid) + .5) / wid, np.arange(gx.shape[0], dtype=np.float32))
        lr, rr = L(sy + Y0), R(sy + Y0)
        mapx = (lr + uu * (rr - lr) - .5 - X0).astype(np.float32)
        lin = to_lin(P)
        k = (w * mm * (.03 + .97 * smooth(gy - y0, .02 * drop, .14 * drop)) * smooth(inside, 0, 3)).astype(np.float32) + 1e-6      # keep the lip's and the rocks' colour out
        rec = cv2.remap(np.dstack([lin * k[..., None], k]), mapx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        rec = cv2.GaussianBlur(rec, (0, 0), sigmaX=.9, sigmaY=c["blur"], borderType=cv2.BORDER_REFLECT) \
        + .01 * cv2.GaussianBlur(rec, (0, 0), sigmaX=6, sigmaY=c["blur"] * 2, borderType=cv2.BORDER_REFLECT)      # neighbours fill thin gaps
        rec = rec[..., :3] / rec[..., 3:]
        base = cv2.remap(rec, (u * wid - .5).astype(np.float32), gy - Y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        ratio = np.clip((lum(lin) + .004) / (lum(base) + .004), .35, 2.8)
        d = np.log(ratio)
        core = move > .5
        d = np.where(mm, d - d[core].mean(), 0) * np.clip(w, 0, 1)
        std = float(d[core].std())
        rng = np.random.default_rng(c["seed"] + 500)
        j = np.interp(u, np.linspace(-.1, 1.1, 40), rng.random(40)).astype(np.float32)
        rgba(OUT / f"flow_{name}.png", .5 + .5 * slope / ln, .5 + .5 / ln, speed / 250, j)
        rgba(OUT / f"coords_{name}.png", (u + .05) / 1.1, tn * c["seconds"] / LOOP, move, s)
        save16(OUT / f"base_{name}.png", to_srgb(base))
        save16(OUT / f"detail_{name}.png", .5 + np.clip(d, -1.2, 1.2) / 2.4)
        hl = base[core][lum(base[core]) >= np.percentile(lum(base[core]), 90)].mean(0)
        st = stream(name, c["seed"], float((r - l).mean()), c["size"], c["strand"], float(speed.max()), c["length"])
        META[name] = dict(box=[int(X0), int(Y0), int(X1), int(Y1)], detail_std=std, bright=[float(v) for v in hl], speed=[float(speed[mm].min()), float(speed[mm].max())],
                          moving=float(move[mm].mean()), **st)
        wet[box] = np.maximum(wet[box], move)
        for y in range(int(y0) + 6, int(y1), 22):
            for q in (.2, .5, .8):
                x = L(y) + q * (R(y) - L(y))
                if m[y, int(min(x, W - 1))]:
                    i, jx = y - Y0, int(x) - X0
                    e = speed[i, jx] / 9 + 3
                    cv2.arrowedLine(view, (int(x), y), (int(x + slope[i, jx] * e), int(y + e)), (255, 225, 90), 1, cv2.LINE_AA, tipLength=.4)
    
    # ---------------------------------------------------------------- river strip: same idea, water coming towards us and closing in on the lip
    m = lab == ids["river_strip"]
    X0, X1, Y0, Y1 = 1259, 1418, 423, 445
    box = np.s_[Y0:Y1, X0:X1]
    gx, gy, mm = xx[box], yy[box], m[box]
    s = np.clip((gy - 428.5) / 10, 0, 1)
    l, r = 1258 + 24 * s, 1420 - 40 * s
    u = np.clip((gx + .5 - l) / (r - l), -.05, 1.05)
    tn = 1 - np.sqrt(np.clip(1 - s * .96, 0, 1)) * .9 - .1 * (1 - s)             # perspective: nearer water crosses the picture faster
    tn = (tn - tn.min()) / (tn.max() - tn.min())
    inside = cv2.distanceTransform(mm.astype(np.uint8), cv2.DIST_L2, 5)
    move = smooth(inside, 0, 2.6) * mm
    lin = to_lin(I[box])
    k = mm.astype(np.float32) + 1e-4
    b = cv2.GaussianBlur(np.dstack([lin * k[..., None], k]), (0, 0), sigmaX=11, sigmaY=.6)
    base = b[..., :3] / b[..., 3:]
    sl = (1 - u) * 2.4 - u * 4.0
    ln = np.hypot(sl, 1)
    rgba(OUT / "flow_river_strip.png", .5 + .5 * sl / ln, .5 + .5 / ln, np.full_like(u, 2.4 / 250), np.zeros_like(u))
    rgba(OUT / "coords_river_strip.png", (u + .05) / 1.1, tn * RIVER["seconds"] / LOOP, move, s)
    save16(OUT / "base_river_strip.png", to_srgb(base))
    rng = np.random.default_rng(RIVER["seed"])
    n, w_ = 512, 320
    sec = n / LOOP
    fleck = shaped(rng, (n, w_), 15, .30 * sec) + .7 * shaped(rng, (n, w_), 6, .20 * sec)
    fine = shaped(rng, (n, w_), 8, .15 * sec)
    wander = shaped(rng, (n, w_), 40, .5 * sec)
    nm = lambda a: (.5 + (a - a.mean()) / a.std() / 8)[::-1]
    rgba(OUT / "stream_river_strip.png", nm(fleck), nm(fine), smooth(fleck / fleck.std(), 1.1, 2.6)[::-1], nm(wander))
    META["river_strip"] = dict(box=[X0, Y0, X1, Y1])
    wet[box] = np.maximum(wet[box], move)
    
    save8(ROOT / "renders/preview/phase04/parts/moving-water.png", np.where(wet[..., None] > 0, I * .35 + wet[..., None] * np.array([.1, .55, .65]), I * .35))
    save8(ROOT / "renders/preview/phase04/parts/fall-flow.png", view / 255)
    json.dump(META, open(OUT / "water.json", "w"), indent=1)
    for k, v in META.items():
        print(k, v)


if __name__ == "__main__":
    main()
