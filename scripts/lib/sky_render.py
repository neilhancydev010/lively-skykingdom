"""Renders for Phase 6 and later. blender -b SCENE.blend --python-exit-code 1 -P scripts/lib/sky_render.py -- JOB...
frames DIR A B STEP [Group.Control=v ...]   existing files are kept, so a stopped render can continue
still DIR NAME F [Group.Control=v ...]   chained with " + ".  Example: still renders/x nolight 40 LIGHT.Master=0
warm OBJECT                    compiles the shaders of one object only; see warm_shaders.sh
A control lives in the node group <Group>_Controls. The .blend is never saved from here."""
import pathlib
import sys
import time

import bpy

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
sc = bpy.context.scene
bpy.context.preferences.system.gpu_shader_workers = 1        # compiling these shaders side by side can use up all memory
sc.render.image_settings.compression = 2
CTL = {(g.name[:-9], n.name): n.outputs[0] for g in bpy.data.node_groups if g.name.endswith("_Controls") for n in g.nodes if n.type == "VALUE"}
REST = {k: s.default_value for k, s in CTL.items()}
for (g_, n_), s_ in CTL.items():                              # a driven value is animation: changing it does not recompile the shaders
    sc[f"{g_}.{n_}"] = float(s_.default_value)
    d = s_.driver_add("default_value").driver
    d.type = "AVERAGE"
    q_ = d.variables.new()
    q_.targets[0].id_type, q_.targets[0].id, q_.targets[0].data_path = "SCENE", sc, f'["{g_}.{n_}"]'

# Blender 5.3 folds values at or near 0 into the shader code and compiles every material anew, all at once, needing over 9 GB.
# Switches a hair away from 0 and 1 let one compiled version serve every still. (Loop time: see build_atmosphere_scene.py.)


def setup(v):
    for k, x in v.items():
        sc[".".join(k)] = float(x) * (1 - 2e-6) + 1e-6
    sc.update_tag()
    for o in sc.objects:
        for m in o.modifiers:
            if m.name == "WindBranches":
                s = next(i for i in m.node_group.interface.items_tree if i.name == "Strength")
                getattr(m.properties.inputs, s.identifier).value = v["VEG", "Branches"] * v["VEG", "Master"]
                o.update_tag()


def shot(path, f):
    sc.frame_set(f)
    sc.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t


for job in " ".join(sys.argv[sys.argv.index("--") + 1:]).split(" + "):
    q = job.split(" ")
    if q[0] == "warm":
        for o in [o for o in sc.objects if o.type == "MESH" and o.name != q[1]]:
            bpy.data.objects.remove(o)
        setup(REST)
        for f in range(40, 44):
            shot(pathlib.Path(bpy.app.tempdir) / "warm.png", f)
        print("WARM", q[1], flush=True)
        continue
    out = ROOT / q[1]
    out.mkdir(parents=True, exist_ok=True)
    if q[0] == "frames":
        setup(REST | {tuple(k.replace("_", " ").split(".", 1)): float(x) for k, x in (z.split("=") for z in q[5:])})
        fs = range(int(q[2]), int(q[3]) + 1, int(q[4]) if len(q) > 4 else 1)
        ts = [shot(out / f"{f:04d}.png", f) for f in fs if not (out / f"{f:04d}.png").exists()]
        if ts:
            print(f"SHOT frames {len(ts)}: first {ts[0]:.2f}s, then mean {sum(ts[1:]) / max(1, len(ts) - 1):.2f}s", flush=True)
    else:
        v = dict(REST)
        for s in q[4:]:
            k, x = s.split("=")
            k = tuple(k.replace("_", " ").split(".", 1))
            assert k in v, (k, sorted(v))
            v[k] = float(x)
        setup(v)
        print(f"SHOT {q[2]} {shot(out / (q[2] + '.png'), int(q[3])):.2f}s", flush=True)
