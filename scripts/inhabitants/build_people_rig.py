"""Phase 7.75, step 1. blender -b --factory-startup --python-exit-code 1 -P scripts/inhabitants/build_people_rig.py -- [render A B STEP [groups]]
Solid people at their true places in front of the project's own camera (blender/people-rig.blend). 'render' draws each person with Cycles at 8 times
the picture's size, adds the shadow they cast along the ground away from the painted sun and the dark of contact under the feet, hides what
stands behind foliage, averages down to one exact picture per frame in assets/inhabitants/seq (colour multiplied by coverage, linear light).
'sheet' draws every person large, for inspection."""
import json
import math
import pathlib
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/inhabitants")]
from exr_out import write
from figure import figure
from people_config import *

bpy.ops.wm.read_factory_settings(use_empty=True)
D, sc, r = bpy.data, bpy.context.scene, bpy.context.scene.render
sc.name = "PEOPLE_RIG"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ROOT / "assets/inhabitants"

m = D.materials.new("PEOPLE_cloth")
m.use_nodes = True
nt = m.node_tree
nt.nodes.clear()
c_, b_, o_ = (nt.nodes.new(n) for n in ("ShaderNodeVertexColor", "ShaderNodeBsdfDiffuse", "ShaderNodeOutputMaterial"))
c_.layer_name = "Col"
b_.inputs["Roughness"].default_value = .8
nt.links.new(c_.outputs[0], b_.inputs[0])
nt.links.new(b_.outputs[0], o_.inputs[0])

cam = D.objects.new("SKY_Camera", D.cameras.new("SKY_Camera"))
cam.data.sensor_width, cam.data.lens, cam.data.shift_y, cam.data.clip_end, cam.data.clip_start = 36, F / W * 36, (HOR - H / 2) / W, 3000, .1
cam.location, cam.rotation_euler = (0, 0, CAM_Z), (math.pi / 2, 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, sc.frame_start, sc.frame_end = W, H, 100 * SS, FPS, 1, 150
sun = D.objects.new("PEOPLE_Sun", D.lights.new("PEOPLE_Sun", "SUN"))
sun.rotation_euler = Vector((-.74, -.42, .44)).to_track_quat("Z", "Y").to_euler()     # as the painter lit the castle: walls turned left and walls turned to us are gold
sun.data.color, sun.data.angle = (1.0, .85, .66), math.radians(2)
sc.collection.objects.link(sun)
w = D.worlds.new("PEOPLE_shade")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.17, .21, .27, 1)              # the blue shade of the plateau
w.node_tree.nodes["Background"].inputs[1].default_value = 1.25
sc.world = w

obs = {}
for n in PEOPLE:
    V, Q, K, _ = figure(n, 0.0)
    me = D.meshes.new("PERSON_" + n)
    me.from_pydata(V.tolist(), [], Q)
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[K, np.ones(len(K))].ravel().astype(np.float32))
    me.materials.append(m)
    me.shade_smooth()
    obs[n] = D.objects.new("PERSON_" + n, me)
    sc.collection.objects.link(obs[n])


def pose(n, t):
    V, _, _, px = figure(n, t)
    me = obs[n].data
    me.vertices.foreach_set("co", V.ravel().astype(np.float32))
    me.update()
    return px


r.engine = "CYCLES"
cy = sc.cycles
cy.samples, cy.use_denoising, cy.device, cy.use_adaptive_sampling, cy.seed, cy.use_animated_seed, cy.max_bounces = 16, False, "CPU", False, 7, False, 2
r.film_transparent, r.use_motion_blur, r.use_persistent_data = True, False, True
r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth, r.image_settings.exr_codec = "OPEN_EXR", "RGBA", "16", "ZIP"
sc.view_settings.view_transform = "Standard"

boxes = {}
for g, c in GROUPS.items():
    P = np.array([figure(n, t)[3] for n in c["who"] for t in ([0] if PEOPLE[n]["do"] != "walk" else np.arange(150) / FPS)])
    if g == "hill":
        P = np.vstack([P, HILL])
    h = max(PEOPLE[n]["tall"] * F / PEOPLE[n]["d"] for n in c["who"])
    boxes[g] = [int(P[:, 0].min() - h), int(P[:, 1].min() - h * 1.45), int(P[:, 0].max() + 2.6 * h), int(P[:, 1].max() + 5)]
OUT.mkdir(exist_ok=True)
json.dump(boxes, open(OUT / "boxes.json", "w"), indent=1)
bpy.context.preferences.filepaths.save_version = 0
if not args:
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/people-rig.blend"), check_existing=False)
print("RIG people", len(obs), "faces", sum(len(o.data.polygons) for o in obs.values()), boxes, flush=True)


def shoot(path, box):
    x0, y0, x1, y1 = box
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + .002) / W, (x1 + .002) / W, 1 - (y1 - .002) / H, 1 - (y0 - .002) / H
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    im = D.images.load(r.filepath)
    im.alpha_mode = "CHANNEL_PACKED"
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    wh = tuple(im.size)
    D.images.remove(im)
    return a.reshape(wh[1], wh[0], 4)[::-1]


def blur(a, s):
    k = np.arange(-int(3 * s) - 1, int(3 * s) + 2)
    k = np.exp(-k * k / (2 * s * s))
    k /= k.sum()
    n = len(k) // 2
    for ax in (0, 1):
        q = np.pad(a, [(n, n) if i == ax else (0, 0) for i in (0, 1)])
        a = sum(w * (q[i:i + a.shape[0]] if ax == 0 else q[:, i:i + a.shape[1]]) for i, w in enumerate(k))
    return a


def inside(poly, X, Y):
    c, n = np.zeros(X.shape, bool), len(poly)
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i], poly[i - 1]
        if ya != yb:
            c ^= ((ya > Y) != (yb > Y)) & (X < (xb - xa) * (Y - ya) / (yb - ya) + xa)
    return c


def shade(A, X, Y, box, foot, n):
    """Dark of the cast shadow (their own outline, laid along the ground away from the painted sun) and of contact under the feet."""
    c = PEOPLE[n]
    h = c["tall"] * F / c["d"]
    v = np.array(foot) - (280, 160)
    v /= np.linalg.norm(v)
    kx, ky = 1.25 * v[0], max(1.25 * v[1] * .8, .16)
    q = (Y - foot[1]) / ky                                                         # height on the body whose shadow falls here
    i = np.clip(((foot[1] - q - box[1]) * SS).astype(int), 0, A.shape[0] - 1)
    j = np.clip(((X - q * kx - box[0]) * SS).astype(int), 0, A.shape[1] - 1)
    s = np.where((q > 0) & (q < 1.05 * h), A[i, j] * (.50 - .30 * np.clip(q / h, 0, 1)), 0)
    wide = .30 if c["do"] != "sit" else .42
    e = ((X - foot[0]) / (wide * F / c["d"])) ** 2 + ((Y - foot[1] - .1) / (.09 * F / c["d"])) ** 2
    return np.maximum(blur(s, .10 * h * SS / 4 + 1), .55 * np.exp(-e * 1.3))


if args and args[0] == "sheet":
    tiles = []
    r.resolution_percentage = 100 * 24
    for n in PEOPLE:
        for k in obs:
            obs[k].hide_render = k != n
        t = {"walk": 2.4, "tell": 1.4, "wave": 2.2, "hoe": 1.2}.get(PEOPLE[n]["do"], .5)
        sun.data.energy = 4.0
        x, y = pose(n, t)
        r.resolution_percentage = int(100 * 24 * PEOPLE[n]["d"] / 334)
        h = 1.8 * F / PEOPLE[n]["d"]
        a = shoot("/tmp/people_sheet.exr" if len(args) < 2 else args[1] + ".exr", [x - .55 * h, y - 1.25 * h, x + .75 * h, y + .15 * h])
        i, j = (np.linspace(0, k - 1, 320).astype(int) for k in a.shape[:2])
        tiles.append(a[i][:, j])
    np.save(args[1] + ".npy", np.stack(tiles).astype(np.float32))

if args and args[0] == "render":
    A0, B0, S0 = (int(x) for x in args[1:4])
    for g in args[4].split(",") if len(args) > 4 else GROUPS:
        t0, c, box, stack = time.time(), GROUPS[g], boxes[g], []
        x0, y0, x1, y1 = box
        X, Y = np.meshgrid(x0 + (np.arange((x1 - x0) * SS) + .5) / SS, y0 + (np.arange((y1 - y0) * SS) + .5) / SS)
        keep = np.ones(X.shape)
        for p in MATTE.get(g, []):
            keep *= 1 - blur(inside(p, X, Y).astype(float), .45 * SS)
        (OUT / "seq" / g).mkdir(parents=True, exist_ok=True)
        sun.data.energy = 4.0 * c["sun"]
        for f in range(A0, B0 + 1, S0):
            rgb, al, dark = np.zeros((*X.shape, 3)), np.zeros(X.shape), np.zeros(X.shape)
            for n in c["who"]:
                for k in obs:
                    obs[k].hide_render = k != n
                foot = pose(n, (f - 1) / FPS)
                a = shoot(OUT / "seq" / g / "part.exr", box)
                assert a.shape[:2] == X.shape, (a.shape, X.shape)
                rgb, al = a[..., :3] + rgb * (1 - a[..., 3:]), a[..., 3] + al * (1 - a[..., 3])
                dark = np.maximum(dark, shade(a[..., 3], X, Y, box, foot, n) * min(1, c["sun"] + .1))
            full = np.dstack([rgb, al + dark * (1 - al)]) * keep[..., None]
            full = np.dstack([blur(full[..., k], .36 * SS) for k in range(4)])                  # as soft as the painting itself
            small = full.reshape(y1 - y0, SS, x1 - x0, SS, 4).mean((1, 3)).astype(np.float32)
            stack.append(small.astype(np.float16))
            write(OUT / "seq" / g / f"{f:04d}.exr", small)
        (OUT / "seq" / g / "part.exr").unlink()
        np.save(OUT / f"seq/{g}.npy", np.stack(stack))
        print(f"RIG {g} {len(stack)} frames, {(time.time() - t0) / len(stack):.2f}s each", flush=True)
