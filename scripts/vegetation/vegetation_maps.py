"""Phase 5, step 1: make assets/vegetation. Run: .venv/bin/python scripts/vegetation/vegetation_maps.py   (accepted layers and masks are only read)"""
from concurrent.futures import ThreadPoolExecutor

import branch_hierarchy as bh
import fractal_tree_system as ft
import leaf_animation as la
from plant_distribution import *
from phase01_common import fill, save16, to_lin, to_srgb

OUT.mkdir(parents=True, exist_ok=True)


def store(name, cyc, Z):
    """Re cos + Im sin of x and y in the four channels."""
    for k, i in zip(cyc, range(len(cyc))):
        a = np.stack([Z[..., i, 0].real, -Z[..., i, 0].imag, Z[..., i, 1].real, -Z[..., i, 1].imag], -1)
        assert np.abs(a).max() < SCALE
        save16(OUT / f"{name}_{k}.png", .5 + a / (2 * SCALE))


def peak(Z, cyc, m, pct=99):
    """Peak travel over the loop, px, at a high percentile of the plant's pixels."""
    v = Z[m]
    v = v[:: max(1, len(v) // 6000)]
    return np.percentile(np.hypot(*np.moveaxis(bh.series(np.moveaxis(v, 1, -1), cyc), 1, 0)).max(-1), pct)


def big_picture(name):
    """Three times finer copy of the layer. Every third texel is the painting itself, so at rest nothing changes,
    and part-pixel movement does not soften it."""
    rgb, a = layer(name)
    x0, y0, x1, y1 = PLANTS[name]["box"]
    lin = to_lin(rgb)
    lin = np.where((a > .02)[..., None], lin, fill(lin, a > .10))[y0:y1, x0:x1]
    a = a[y0:y1, x0:x1]
    up = lambda z: cv2.resize(z.astype(np.float32), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    pm, ua, flat = up(lin * a[..., None]), up(a), up(lin)
    c = np.where((ua > .02)[..., None], pm / np.maximum(ua, .02)[..., None], flat)
    c[1::3, 1::3], ua[1::3, 1::3] = lin, a
    save16(OUT / f"{name}_paint.png", np.dstack([to_srgb(c), np.clip(ua, 0, 1)]))


def plant(name, tree=None):
    c = PLANTS[name]
    box = x0, y0, x1, y1 = c["box"]
    rgb, a = layer(name)
    m, f = plant_mask(name), edge_fade()
    big_picture(name)
    leaf, tilt, lab, C = la.leaf_field(name, rgb, a, m, box, tree["pos"] if tree else None)
    cut = np.s_[y0:y1, x0:x1]
    on = (a[cut] > .5) & (m[cut] > .5)
    reach = m[cut] * f[cut]
    leaf *= reach[..., None, None]
    leaf *= c["leaf"] / peak(leaf, FLUT, on, 98)
    store(name, FLUT, leaf)
    info = f"{name}: {len(C)} leaves"
    if not tree:
        sway, P = la.clump_field(name, m, box)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        if name == "shrub":
            reach = reach * (.10 + .90 * np.clip((738 - yy) / 100, 0, 1) ** 1.3)
        if name == "near_flowers":
            top = np.where((a > .5).any(0), (a > .5).argmax(0), H)[None, x0:x1]
            reach = reach * (.45 + .55 * np.exp(-np.maximum(yy - top, 0) / 45))
        sway *= reach[..., None, None]
        if name == "ruins_near":                                       # hanging vines: slow, late, more at the tip
            late = bh.delay(xx, yy, c["depth"], c["wind"])
            for i, (t0, t1, pts) in enumerate(VINES):
                w = blur(morph(poly(pts), 1), 1.6)[cut]
                hang = np.clip((yy - t0) / (t1 - t0), 0, 1)
                sp = bh.spring(np.array(.42 + .05 * (i % 4)), np.array(.30))
                v = bh.spectrum(late + .25 * hang + .13 * i) * sp
                z = np.stack([v, v * .18], -1) * (1.15 * (.12 + .88 * hang))[..., None, None] * .55
                sway = sway * (1 - w[..., None, None]) + z * w[..., None, None]
        k = c["sway"] / peak(sway, SWAY, on, 98)
        store(name, SWAY, sway * k)
        info += f", {len(P)} clumps, sway {peak(sway * k, SWAY, on, 50):.2f} px middle, {peak(sway * k, SWAY, on):.2f} px most"
    L = blur((rgb @ np.array([.2126, .7152, .0722], np.float32)), 1.2)
    yy, xx = np.mgrid[:H, :W]
    sun = np.exp(-np.hypot(xx - 280, yy - 160) / 300)
    through = np.clip(.35 + .65 * sun + .3 * smooth(L, .25, .5), 0, 1)
    save16(OUT / f"{name}_tilt.png", np.dstack([.5 + tilt / 2, (m * smooth(a, .02, .5))[cut], through[cut]]))
    np.savez_compressed(ROOT / f"renders/preview/phase05/parts/leaves_{name}.npz", lab=lab, C=C)
    print(info)


t = ft.grow()
ft.save(t)
f, u, th = bh.tree_field(t, PLANTS["tree_leaves"]["box"])
store("branch", SWAY, f)
S = np.hypot(*np.moveaxis(bh.series(np.moveaxis(u, 1, -1), SWAY), 1, 0)).max(-1)
print("tree:", len(t["pos"]), "nodes,", t["traced"], "traced; peak px by level", {int(l): (int((t["level"] == l).sum()), round(float(np.median(S[t["level"] == l])), 2), round(float(S[t["level"] == l].max()), 2)) for l in range(5)})
gx = np.abs(np.diff(bh.series(np.moveaxis(f[::3, :, :, :], 2, -1), SWAY)[..., ::10], axis=1)).max()
print("steepest bend px per px", round(float(gx), 3))
np.savez_compressed(ROOT / "renders/preview/phase05/parts/tree_motion.npz", u=u)
with ThreadPoolExecutor(3) as ex:
    list(ex.map(lambda n: plant(n, t if n == "tree_leaves" else None), PLANTS))

# plateau woods, and the flower glow with its soft fall-off
src = cv2.imread(str(ROOT / "assets/source/source.png"))[:, :, ::-1].astype(np.float32) / 255
lab = cv2.cvtColor(src, cv2.COLOR_RGB2LAB)
_, a = (lambda z: (z[..., :3], z[..., 3]))(load16(LAYERS / "05_plateau.png"))
reg = blur(np.maximum(load16(MASKS / "region_plateau.png"), load16(MASKS / "region_valley_woods.png")), 2)
far = smooth(-lab[..., 1] + .3 * np.maximum(lab[..., 2], 0), 4, 10) * reg * a
g = load16(MASKS / "glow_flowers.png")
g = g if g.ndim == 2 else g[..., 0]
halo = blur(g, 3) * .5 + blur(g, 9) * 1.2
save16(OUT / "far_and_glow.png", np.dstack([blur(far, 1.2), g, np.clip(halo, 0, 1)]))
print("glow", round(float(g.max()), 2), "halo", round(float(halo.max()), 2))

rgbs = cv2.imread(str(ROOT / "assets/source/source.png"))[:300, :800]
cv2.imwrite(str(ROOT / "renders/preview/phase05/parts/skeleton.png"), ft.draw(cv2.resize(rgbs, None, fx=2.4, fy=2.4, interpolation=cv2.INTER_CUBIC), t["pos"], t, 2.4))
