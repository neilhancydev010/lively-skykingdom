"""Phase 5 renders. blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/vegetation/veg_render.py -- JOB [args]
frames DIR A B    frames A..B of the full scene (existing files are kept, so a stopped render can continue)
still NAME F [Control=value ...]    chained with " + ". "only=Leaves,Branches" turns the other plant systems off. Water stays on.
The .blend is never saved from here."""
import pathlib
import sys
import time

import bpy

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
sc = bpy.context.scene
a = sys.argv[sys.argv.index("--") + 1:]
ctl = bpy.data.node_groups["VEG_Controls"].nodes
sc.render.image_settings.compression = 2
ALL = {n.name: n.outputs[0].default_value for n in ctl if n.type == "VALUE"}


def setup(v):
    for n, x in v.items():
        ctl[n].outputs[0].default_value = x
    for o in sc.objects:                                      # the branch bending lives in modifiers
        for m in o.modifiers:
            if m.name == "WindBranches":
                s = next(i for i in m.node_group.interface.items_tree if i.name == "Strength")
                getattr(m.properties.inputs, s.identifier).value = v["Branches"] * v["Master"]
                o.update_tag()


def shot(path, f):
    sc.frame_set(f)
    sc.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    t = time.time() - t
    print(f"SHOT {path.stem} {t:.2f}s", flush=True)
    return t


if a[0] == "frames":
    out = ROOT / a[1]
    out.mkdir(parents=True, exist_ok=True)
    ts = [shot(out / f"{f:04d}.png", f) for f in range(int(a[2]), int(a[3]) + 1) if not (out / f"{f:04d}.png").exists()]
    if len(ts) > 1:
        print(f"SHOT TOTAL first {ts[0]:.2f}s, then mean {sum(ts[1:]) / (len(ts) - 1):.2f}s")
else:
    for job in " ".join(a[1:]).split(" + "):
        name, f, *sets = job.split(" ")
        v = dict(ALL)
        for s in sets:
            k, x = s.split("=")
            if k == "only":
                v = {n: float(n == "Master" or n.replace(" ", "_") in x.split(",")) for n in ALL}
            else:
                v[k.replace("_", " ")] = float(x)
        setup(v)
        shot(ROOT / "renders/preview/phase05/parts" / f"{name}.png", int(f))
