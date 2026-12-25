"""The cinematic stage in plain numbers. Blender's compositor does the same sums (build_cinema_scene.py); the tests compare the two."""
import pathlib

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
from cinema_config import *

LW = np.array([.2126, .7152, .0722], np.float32)
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
step = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
ON = dict(sun=1., air=1., water=1., sky=1., colour=1.)
SHAFT_C, MIST_C = np.float32((1.0, .73, .42)), np.float32((1.0, .84, .62))


def maps():
    D = ROOT / "assets/cinema_final"
    return dict(gain=np.load(D / "gain.npy").astype(np.float32), haze=np.load(D / "haze.npy").astype(np.float32), keep=np.load(D / "keep.npy").astype(np.float32), mask=np.load(D / "masks.npy").astype(np.float32), mov=np.load(D / "moving.npy", mmap_mode="r"))


def look(img, f, K, on={}):
    """img: linear RGB; f: frame 1..150."""
    o = {**ON, **on}
    pool, falls, leaves, flowers, skyish, cascade = K["mask"]
    m = cv2.resize(np.asarray(K["mov"][(f - 1) % N], np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    y = img @ LW
    wet = np.clip(falls + pool + cascade, 0, 1)
    use = o["sun"] * (1 - skyish - wet).clip(0) + o["sky"] * skyish + o["water"] * wet
    x = img * (1 + (K["gain"] - 1) * use[..., None]) * (1 + (m[..., :1] - 1) * o["sun"])
    x = np.maximum(x + K["haze"] * o["air"], 0)
    # sun in thin leaves and on ripples: only what is already lit gains
    thin = (leaves * .40 + flowers * .26) * step(y, .05, .30) * step(1 - y, .2, .6) * o["sun"]
    x = x * (1 + thin[..., None] * np.float32((1.0, .92, .30)))
    glint = (pool * .55 * step(y, .42, .85) + falls * .18 * step(y, .30, .60)) * o["water"]
    x = x * (1 + glint[..., None] * np.float32((1.0, .90, .70)))
    x = x * (1 + (pool * .16 * step(1 - y, .55, .85) * o["water"])[..., None] * np.float32((-.55, .65, .75)))
    x = x + m[..., 1:2] * SHAFT_C * o["sun"] * (1 - .92 * step(x @ LW, .10, .75))[..., None]      # bright sky has no room for more light
    b = m[..., 3] * SHAFT["beam"] * o["sun"]
    x = x * (1 + b[..., None] * np.float32((1.0, .84, .62))) + (np.maximum(b, 0) * .13)[..., None] * SHAFT_C
    x = x + (m[..., 2:3] * .055 * step(y, .06, .40)[..., None]) * MIST_C * o["water"]
    if o["colour"]:
        k = o["colour"]
        hi = x * step(x @ LW, .55, 1.1)[..., None]                                       # halation: the sun and its reflection only
        x = x + k * (.035 * cv2.GaussianBlur(hi, (0, 0), 9) + .030 * cv2.GaussianBlur(hi, (0, 0), 42)) * np.float32((1, .86, .66))
        y = np.maximum(x @ LW, 1e-5)
        t = y ** .4545                                                                    # tone in perceptual steps: deeper lower mids, open mids, soft shoulder
        c = t + .052 * np.sin(2 * np.pi * np.clip(t, 0, 1) - np.pi) * np.where(t < .5, .70, .80)
        c = np.where(c > .80, .80 + .205 * (1 - np.exp(-np.maximum(c - .80, 0) / .205)), c)
        g = np.maximum(c, .55 * t) ** 2.2 / y
        z = x * (1 + (g - 1) * k)[..., None]
        y = z @ LW
        green = step(z[..., 1] - z[..., 2], .0, .05)
        sat = 1 + k * (.13 + .22 * green) * step(y, .01, .10) * (1 - step(y, .55, .95))
        z = y[..., None] + (z - y[..., None]) * sat[..., None]
        sh, hl = (1 - step(y, .02, .22))[..., None], step(y, .30, .80)[..., None]
        x = z * (1 + k * (sh * np.float32((-.030, .004, .030)) + hl * np.float32((.020, .003, -.026))))
    x = x + (img - x) * K["keep"][..., None]                                               # the sun and its rays as accepted in Phase 8
    return np.clip(x, 0, 1)
