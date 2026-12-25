"""Phase 4 renders. blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/water/water_render.py -- JOB [args]
frames DIR A B    frames A..B of the full scene (existing files are kept, so a stopped render can continue)
still NAME F [Control=value ...]    one frame with some controls changed. "only=Cascade" turns every other system off.
The .blend is never saved from here."""
import pathlib
import sys
import time

import bpy

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
sc = bpy.context.scene
a = sys.argv[sys.argv.index("--") + 1:]
ctl = bpy.data.node_groups["WATER_Controls"].nodes if "WATER_Controls" in bpy.data.node_groups else {}
sc.render.image_settings.compression = 2                       # quicker to write; the picture is the same
SYSTEMS = [n.name for n in ctl if n.type == "VALUE" and n.name != "Master"] if ctl else []


def shot(path, f):
    sc.frame_set(f)
    sc.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"SHOT {path.stem} {time.time() - t:.2f}s", flush=True)
    return time.time() - t


if a[0] == "frames":
    out = ROOT / a[1]
    out.mkdir(parents=True, exist_ok=True)
    ts = [shot(out / f"{f:04d}.png", f) for f in range(int(a[2]), int(a[3]) + 1) if not (out / f"{f:04d}.png").exists()]
    if len(ts) > 1:
        print(f"SHOT TOTAL first {ts[0]:.2f}s, then mean {sum(ts[1:]) / (len(ts) - 1):.2f}s")
else:                                                       # still jobs may be chained with "+"
    default = {n: ctl[n].outputs[0].default_value for n in SYSTEMS + ["Master"]}
    for job in " ".join(a[1:]).split(" + "):
        name, f, *sets = job.split(" ")
        for n, v in default.items():
            ctl[n].outputs[0].default_value = v
        for s in sets:
            k, v = s.split("=")
            if k == "only":
                for n in SYSTEMS:
                    ctl[n].outputs[0].default_value = float(n.replace(" ", "_") in v.split(","))
            else:
                ctl[k.replace("_", " ")].outputs[0].default_value = float(v)
        shot(ROOT / "renders/preview/phase04/parts" / f"{name}.png", int(f))
