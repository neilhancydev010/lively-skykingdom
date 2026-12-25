"""Renders passes from the light rig. blender -b blender/light-rig.blend --python-exit-code 1 -P scripts/lighting/lighting_passes.py -- OUTDIR JOB...
JOB = name:light:gi:samples:frames, chained.  light = sun | sky | both | motes(ignored)   gi = see global_illumination.py, or cycles
frames = 40 or 1-150/2.  Each frame is saved as OUTDIR/name_FFFF.npz with the passes as half floats."""
import pathlib
import sys
import time

import bpy
import numpy as np
import OpenImageIO as oiio

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/lighting")]
import global_illumination as gi
import shadow_system

a = sys.argv[sys.argv.index("--") + 1:]
out = pathlib.Path(a[0]) if a[0].startswith("/") else ROOT / a[0]
out.mkdir(parents=True, exist_ok=True)
sc = bpy.data.scenes["LIGHT_RIG"]
bpy.context.window.scene = sc
vl, r = sc.view_layers[0], sc.render
shadow_system.quality(sc)
r.film_transparent = True
r.image_settings.media_type = "MULTI_LAYER_IMAGE"
r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
r.image_settings.color_depth = "16"
sun, bg = bpy.data.lights["RIG_Sun"], next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
E0 = sun.energy


def read(f):
    p = {}
    for j in range(oiio.ImageBuf(f).nsubimages):
        b = oiio.ImageBuf(f, j, 0)
        x = b.get_pixels(oiio.HALF)
        for i, c in enumerate(b.spec().channelnames):
            k, ch = c.rsplit(".", 1)
            p.setdefault(k.split(".")[-1].replace(" ", "_"), {})[ch] = x[..., i]
    return {k: np.stack([v[c] for c in "RGB"] if "R" in v else list(v.values()), -1) for k, v in p.items()}



def alpha(f):
    """Coverage of the shapes: tells a leaf that moved off a pixel from a leaf that fell into shade."""
    for j in range(oiio.ImageBuf(f).nsubimages):
        b = oiio.ImageBuf(f, j, 0)
        for i, c in enumerate(b.spec().channelnames):
            if c.endswith("Combined.A"):
                return b.get_pixels(oiio.HALF)[..., i:i + 1]


for job in a[1:]:
    name, light, method, n, frames = job.split(":")
    sun.energy = E0 if light in ("sun", "both") else 0
    bg.inputs["Strength"].default_value = 1.0 if light in ("sky", "both") else 0
    cyc = method == "cycles"
    r.engine = "CYCLES" if cyc else "BLENDER_EEVEE"
    r.resolution_percentage = 50 if cyc else 100
    for p, v in dict(shadow=not cyc, ambient_occlusion=not cyc, diffuse_direct=True, diffuse_indirect=cyc, diffuse_color=True, emit=False, z=True).items():
        setattr(vl, "use_pass_" + p, v)
    if cyc:
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.device = int(n), True, 4, "CPU"
    else:
        gi.setup(sc, method)
        sc.eevee.taa_render_samples = int(n)
    rng, _, st = frames.partition("/")
    lo, _, hi = rng.partition("-")
    ts = []
    for f in range(int(lo), int(hi or lo) + 1, int(st or 1)):
        t = out / f"{name}_{f:04d}.npz"
        if t.exists():
            continue
        sc.frame_set(f)
        r.filepath = str(out / "_tmp.exr")
        t0 = time.time()
        bpy.ops.render.render(write_still=True, scene=sc.name)
        ts.append(time.time() - t0)
        P = read(r.filepath)
        A = alpha(r.filepath)
        if "/" in frames:                                    # sequences keep only what moves
            P = {k: P[k][..., :1] for k in ("Shadow", "Ambient_Occlusion")} | {"Cover": A}
        np.savez(t, **P)
    (out / "_tmp.exr").unlink(missing_ok=True)
    if ts:
        print(f"PASS {name} {light} {method} {n} samples: first {ts[0]:.1f}s, then {np.mean(ts[1:]) if len(ts) > 1 else 0:.2f}s", flush=True)
