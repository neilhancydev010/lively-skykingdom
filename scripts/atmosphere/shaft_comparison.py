"""Register test for technique 10: the EEVEE volume rays against an image-based radial shaft (bright sky smeared away from the sun).
Run: .venv/bin/python scripts/atmosphere/shaft_comparison.py   Writes renders/preview/phase07/ray-methods.png"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lib"), str(ROOT / "scripts/atmosphere")]
from atm_config import *
from clips import *

P = ROOT / "renders/preview/phase07"
rd = lambda p: cv2.imread(str(p), -1)[..., :3].astype(np.float32) / 65535
L = np.array([.0722, .7152, .2126], np.float32)
yy, xx = np.mgrid[:H, :W].astype(np.float32)
r = np.hypot(xx - SUN[0], yy - SUN[1])
FR = range(1, 151, 6)


def shaft(o):
    """The usual screen-space method: 96 samples from each pixel towards the sun, over what is bright in the picture."""
    b = np.clip((o @ L - .62) / .3, 0, 1) * np.exp(-(r / 260) ** 2)
    out = np.zeros_like(b)
    for i in range(96):
        k = 1 - .9 * i / 96
        out += cv2.remap(b, SUN[0] + (xx - SUN[0]) * k, SUN[1] + (yy - SUN[1]) * k, cv2.INTER_LINEAR) * .975 ** i
    return out


O = [rd(P / f"off/{f:04d}.png") for f in FR]
A = np.stack([shaft(o) for o in O])
B = np.stack([rd(P / f"rays/{f:04d}.png") @ L - o @ L for f, o in zip(FR, O)])
z = (r > 130) & (r < 420) & (yy > 330) & (yy < 540) & (xx < 330)                 # ruins and slope, where rays are seen
A *= B.mean(0)[z].mean() / A.mean(0)[z].mean()


def across(m):
    g = cv2.GaussianBlur(m, (0, 0), 2)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    dx, dy = xx - SUN[0], yy - SUN[1]
    return np.abs((gy * dx - gx * dy) / r)[z].mean() / np.abs((gx * dx + gy * dy) / r)[z].mean()


for n, X in (("volume", B), ("image shaft", A)):
    m = X.mean(0)
    print(f"{n}: contrast between ray and gap {m[z].std() / m[z].mean():.2f}, moves with the leaves {(X.std(0)[z] / np.maximum(m[z], 1e-3)).mean():.3f}, across/along {across(m):.1f}, light added over open sky {m[(r < 300) & (yy < 320) & (xx > 330)].mean():.4f}")
b = (0, 60, 640, 540)
f8 = lambda a: np.clip(a * 255, 0, 255).astype(np.uint8)
o = O[12]
im = [(o + A[12][..., None] * np.array([.62, .84, 1.12]), "image-based shaft, same average light"), (rd(P / "rays/0073.png"), "EEVEE volume, used"),
      (np.repeat(A[12][..., None] * 5, 3, 2) + .1, "shaft alone, x5"), (np.repeat(B[12][..., None] * 5, 3, 2) + .1, "volume alone, x5")]
t = [label(crop(f8(a), b, 948, 800), s) for a, s in im]
cv2.imwrite(str(P / "ray-methods.png"), np.vstack([np.hstack(t[:2]), np.hstack(t[2:])]))
