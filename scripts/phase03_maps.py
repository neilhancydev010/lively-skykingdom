#!/usr/bin/env python3
"""Phase 3, step 1: where each material lies. Reads Phase 1 and 2 assets, writes only assets/materials/.

splat_a: rock, moss, soil      splat_b: grass, stone, bark      splat_c: leaf, wet, glow
detail:  block variation (0.5 = none), edge wear, light through leaves
interior: recess u, v (0.5 = centre), recess mask
form:    slope of the painted relief (0.5 = flat), x right, y down
normal:  gentle surface direction for light response, seen from the camera (x right, y towards viewer, z up)
albedo_*: each solid layer with most of its broad light removed, for the hidden light-receiving shapes only
"""
import json

from scipy import ndimage as ndi

from phase01_common import *

OUT = ROOT / "assets/materials"
OUT.mkdir(exist_ok=True)
I = source()
Lin = to_lin(I)
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
M = {n: lab == v for n, v in ids.items()}
names = [n[3:-4] for n in json.load(open(LAYERS / "stack.json"))["back_to_front"]]
ly = lambda n: load16(MASKS / f"layer_{n}.png")
U = lambda *n: np.any([M[i] for i in n], 0)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
L = lum(I)
rng = np.random.default_rng(3)


def noise(s):
    n = blur(rng.standard_normal((H, W)), s)
    return n / n.std()


# ---------------------------------------------------------------- splat weights
hsv = cv2.cvtColor(I, cv2.COLOR_RGB2HSV)
hue, sat, val = blur(hsv[..., 0], .01), hsv[..., 1], hsv[..., 2]
green = smooth(hue, 42, 58) * (1 - smooth(hue, 125, 160)) * smooth(sat, .16, .34)
green = np.clip(guided(I, green.astype(np.float32), 3, 1e-3), 0, 1)
# Earth shows in the dark pockets between plants, never on open rock.
dark_earth = smooth(.19 - blur(L, 1.5), 0, .07) * (1 - green) * smooth(blur(green, 7), .15, .4)
w = {k: np.zeros((H, W), np.float32) for k in ("rock", "moss", "soil", "grass", "stone", "bark", "leaf")}


def put(mask, **k):
    for n, v in k.items():
        w[n] = np.where(mask, v, w[n])


rocky = U("boulders", "pool_rim", "front_boulders", "ledge")
put(rocky, moss=green, soil=dark_earth * .7, rock=(1 - green) * (1 - dark_earth * .7))
put(M["flower_slope"], grass=np.maximum(green, .45), soil=dark_earth * .55, rock=np.clip(1 - np.maximum(green, .45) - dark_earth * .55, 0, 1))
# Haze turns the plateau's trees blue-green, so compare green with the other two channels instead of using hue.
hazy = smooth(blur(I[..., 1] - (I[..., 0] * .55 + I[..., 2] * .45), 1.5), .0, .035)
hazy = np.maximum(green, np.clip(guided(I, hazy.astype(np.float32), 3, 1e-3), 0, 1))
put(U("plateau", "valley_woods"), grass=hazy, soil=0, rock=1 - hazy)
put(U("mountain", "islands", "far_ridge", "far_cliff"), rock=1.0)
put(M["arches"], stone=1 - green, leaf=green)
put(U("castle", "ruins_right"), stone=1 - .8 * green, moss=.8 * green)
put(U("shrub", "bushes", "near_flowers", "lily_pads"), leaf=1.0)
limb = ly("tree_limbs")
put(M["tree"], bark=limb * (1 - .7 * green), moss=limb * .7 * green, leaf=1 - limb)
tot = sum(w.values())
solid = tot > 0
w = {k: np.where(solid, blur(v, .8) / np.maximum(sum(blur(x, .8) for x in w.values()), 1e-4), 0) for k, v in w.items()}

# Wet rock: just above the waterline, beside the cascade, and where the big falls throw spray.
water = U("pool", "cascade")
_, iy = ndi.distance_transform_edt(~water, return_indices=True)[0], None
near_w = ndi.distance_transform_edt(~water)
near_c = ndi.distance_transform_edt(~M["cascade"])
near_f = ndi.distance_transform_edt(~U("fall_right", "fall_centre", "fall_left", "fall_broken"))
reach = np.clip(1 + .35 * noise(7), .45, 1.8)
wet = np.maximum.reduce([(1 - smooth(near_w / reach, 5, 20)) * rocky, (1 - smooth(near_c / reach, 14, 46)) * M["boulders"],
                         .7 * (1 - smooth(near_f / reach, 3, 20)) * smooth(noise(9), -.8, .8) * U("plateau") * (yy > 430)])
wet = blur(np.clip(wet, 0, 1) * np.clip(w["rock"] + .35 * w["moss"] + .5 * w["soil"], 0, 1), 1.2)

glow = load16(MASKS / "glow_flowers.png")
glow = glow if glow.ndim == 2 else glow[..., 0]

# ---------------------------------------------------------------- block variation: cells follow painted joints
var = np.full((H, W), .5, np.float32)
for region, (dx, dy) in ((M["arches"], (15, 12)), (M["ledge"], (30, 15)), (U("castle", "ruins_right"), (8, 8)),
                         (U("tree", "bushes", "shrub", "near_flowers", "lily_pads"), (10, 9))):       # leaf clumps
    g = cv2.morphologyEx(blur(I, 1), cv2.MORPH_GRADIENT, np.ones((3, 3))).max(-1)
    mk = np.zeros((H, W), np.int32)                          # jittered grid of seeds, grown until they meet at painted joints
    n = 0
    for r_, y in enumerate(range(dy // 2, H, dy)):
        for x in range(dx // 2 + (r_ % 2) * dx // 2, W, dx):
            y1, x1 = np.clip(y + rng.integers(-2, 3), 0, H - 1), np.clip(x + rng.integers(-3, 4), 0, W - 1)
            if region[y1, x1]:
                n += 1
                mk[y1, x1] = n
    cells = ndi.watershed_ift((np.clip(g * 1.5, 0, 1) * 255).astype(np.uint8), mk)
    var = np.where(region, rng.uniform(0, 1, n + 1)[cells], var)
    print("blocks", n)
var = blur(var, .8)

# ---------------------------------------------------------------- edge wear: convex, exposed, not already painted light
geo = load16(ROOT / "assets/geometry/ruins_near.png")
stone = M["arches"] & (w["stone"] > .5)
prof = blur(np.clip(ndi.distance_transform_edt(M["arches"]) / 6, 0, 1), 1)
ridge = blur(L, 1.2) - blur(L, 5)
edge = np.clip((blur(prof, 1) - blur(prof, 4)) * 3, 0, 1) * .5 + np.clip(ridge / .06, 0, 1) * .8
edge = np.clip(edge, 0, 1) * (1 - smooth(L, .45, .7)) * blur(stone, 1)

# ---------------------------------------------------------------- light through leaves, near the painted sun
sun_d = np.hypot(xx - 279, yy - 160)
thin = np.exp(-(sun_d / 260) ** 2) * w["leaf"] * U("tree") * smooth(L, .12, .4)

# ---------------------------------------------------------------- dark recesses in the castle
c = M["castle"] & (yy > 200)
dk = c & (blur(L, .8) < blur(L, 9) - .045) & (green < .4)
dk = ndi.binary_opening(dk, np.ones((3, 2)))
lb, n = ndi.label(dk)
uv = np.full((H, W, 2), .5, np.float32)
im = np.zeros((H, W), np.float32)
kept = 0
for i, s in enumerate(ndi.find_objects(lb), 1):
    m = lb[s] == i
    h, wd = m.shape
    if m.sum() < 28 or h < 1.25 * wd or wd < 4 or wd > 18 or m.mean() < .5 or h > 45:
        continue
    y, x = np.mgrid[0:h, 0:wd]
    uv[s][m] = np.stack([(x + .5) / wd, (y + .5) / h], -1)[m]
    im[s][m] = 1
    kept += 1
print("recesses", kept)
im = blur(im, .7)

# ---------------------------------------------------------------- relief that follows the painted cracks and forms
FORM = np.zeros((H, W, 2), np.float32)
lg = np.log(L + .03)
for grp in (("mountain",), ("islands", "far_ridge", "far_cliff"), ("plateau", "valley_woods"), ("castle", "ruins_right"), ("arches", "bushes"),
            ("ledge", "flower_slope", "boulders"), ("pool_rim",), ("front_boulders",), ("tree",), ("shrub",), ("near_flowers",), ("lily_pads",)):
    m = U(*grp).astype(np.float32)
    inside = lambda s: blur(lg * m, s) / np.maximum(blur(m, s), 1e-3)        # never mixes in the sky behind an edge
    band = inside(1.1) - inside(6)
    band = np.tanh(band / (2 * band[m > 0].std())) * blur(morph(m > 0, -2), 1.5)
    g = np.dstack([cv2.Sobel(band, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(band, cv2.CV_32F, 0, 1, scale=1 / 8)])
    FORM += g / (g[m > 0].std() * 6) * m[..., None]           # 6 standard deviations fill the range
FORM = np.clip(FORM * .5 + .5, 0, 1)

# ---------------------------------------------------------------- gentle normals, slopes limited, in picture space
hgt = np.zeros((H, W), np.float32)
nx = np.zeros((H, W), np.float32)
nz = np.zeros((H, W), np.float32)
UPRIGHT = {"boulders": .25, "pool_rim": .6, "front_boulders": .4, "ledge": .25, "flower_slope": .55, "near_flowers": .35, "bushes": .3}
for i, nme in enumerate(names):
    g = json.load(open(ROOT / "assets/geometry/geometry.json"))["layers"][nme]
    e = load16(ROOT / f"assets/geometry/{nme}.png")
    z = np.log(g["near"]) + e[..., 0] * np.log(g["far"] / g["near"])
    px = 1793 * (blur(z, 2.5) + g["relief"] * 2 * (.5 - blur(e[..., 1], .8)))          # height in pixels, larger = farther
    sx, sy = cv2.Sobel(px, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(px, cv2.CV_32F, 0, 1, scale=1 / 8)
    k = .9
    a = ly(nme)
    nx = nx * (1 - a) + a * k * np.tanh(sx / 2.5)
    nz = nz * (1 - a) + a * k * np.tanh(-sy / 2.5)
N = np.stack([nx, -np.ones_like(nx), nz], -1)
for r_, t in UPRIGHT.items():
    N[..., 2] += t * blur(M[r_], 4)
N = blur(N, 1)
N /= np.linalg.norm(N, axis=-1, keepdims=True)

# ---------------------------------------------------------------- albedo estimate, one per solid layer
TARGET = {"rock": .20, "moss": .11, "soil": .09, "grass": .13, "stone": .26, "bark": .10, "leaf": .10}
tgt = sum(w[k] * v for k, v in TARGET.items())
for i, nme in enumerate(names):
    if nme in ("sky", "cloud_mid", "cloud_sea", "cloud_front", "pool", "falls", "cascade"):
        continue
    c = to_lin(load16(LAYERS / f"{i:02d}_{nme}.png")[..., :3])
    lg = np.log(lum(c) + .004)
    lit = np.maximum(np.exp(blur(lg, 18)), .012)
    own = blur((ly(nme) > .5) & solid, 14)
    mean = float(tgt[(ly(nme) > .5) & solid].mean())
    alb = np.clip(c / lit[..., None] * (tgt * own + mean * (1 - own))[..., None], .015, .55)
    save8(OUT / f"albedo_{nme}.png", to_srgb(alb))

s16 = lambda n, *c: save16(OUT / f"{n}.png", np.dstack(c))
s16("splat_a", w["rock"], w["moss"], w["soil"])
s16("splat_b", w["grass"], w["stone"], w["bark"])
s16("splat_c", w["leaf"], wet, glow)
s16("detail", var, edge, thin)
s16("interior", uv[..., 0], uv[..., 1], im)
s16("form", FORM[..., 0], FORM[..., 1], np.zeros((H, W)))
s16("normal", *(N[..., i] * .5 + .5 for i in range(3)))
s = sum(w.values())
print("splat sum on solids: min %.4f max %.4f" % (s[solid].min(), s[solid].max()))
print({k: f"{100 * v.mean():.1f}%" for k, v in w.items()}, f"wet {100 * (wet > .3).mean():.2f}% glow {100 * (glow > .3).mean():.2f}%")
C = dict(rock=(.55, .55, .6), moss=(.45, .8, .1), soil=(.45, .25, .1), grass=(.1, .55, .15), stone=(.95, .75, .5), bark=(.6, .3, .5), leaf=(.1, .8, .7))
m = sum(v[..., None] * np.array(C[k]) for k, v in w.items())
m = np.where(solid[..., None], .75 * m + .25 * L[..., None], .35 * L[..., None])
m = m * (1 - wet[..., None]) + wet[..., None] * np.array([.1, .3, 1])
(ROOT / "renders/preview/phase03/parts").mkdir(parents=True, exist_ok=True)
save8(ROOT / "renders/preview/phase03/parts/splat.png", m)
save8(ROOT / "renders/preview/phase03/parts/maps.png", np.vstack([np.hstack([np.dstack([var] * 3), np.dstack([edge, thin, im])]), np.hstack([N * .5 + .5, m])]))
