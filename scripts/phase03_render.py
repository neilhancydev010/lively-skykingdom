"""Phase 3 previews and timings. blender -b blender/sky-kingdom.blend -P scripts/phase03_render.py -- JOB
One job per run. The .blend is never saved from here."""
import pathlib
import sys
import time

import bpy

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
OUT = ROOT / "renders/preview/phase03/parts"
OUT.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
ctl = bpy.data.node_groups["SKY_Strength"].nodes if "SKY_Strength" in bpy.data.node_groups else None


def shot(name):
    sc.render.filepath = str(OUT / f"{name}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"SHOT {name} {time.time() - t:.2f}s", flush=True)


def job_on():
    shot("on")


def job_off():
    ctl["Strength"].outputs[0].default_value = 0
    shot("off")


def job_noglow():
    ctl["Flower Glow"].outputs[0].default_value = 0
    shot("noglow")


def job_strong():
    """Three times too strong, only to make the materials easy to judge."""
    ctl["Strength"].outputs[0].default_value = 3
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == "MIX" and n.data_type == "VECTOR":
                n.clamp_factor = False
    shot("strong")


def job_surfaces():
    """The hidden light-receiving shapes, lit by the scene's own lamps, without the painting's light."""
    for o in sc.objects:
        if o.name.startswith(("PLATE_", "PROXY_")):
            show = o.name.startswith("PROXY_")
            o.hide_render, _ = not show, o.hide_set(not show)
    for n in sc.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[1].default_value = .8
    bpy.data.lights["SKY_Key"].energy = 2.5
    bpy.data.lights["SKY_Sun"].energy = 0      # it needs Phase 6 shadows to look right here
    shot("surfaces")


def job_bench():
    """Six frames; the first also loads shaders and textures, so it is reported apart. Works on the Phase 2 file too."""
    times = []
    for f in range(1, 7):
        sc.frame_set(f)
        t = time.time()
        shot("bench_a" if f == 2 else "bench_b")
        times.append(time.time() - t)
    print(f"SHOT BENCH first {times[0]:.2f}s, then mean {sum(times[1:]) / 5:.2f}s per frame")


globals()["job_" + sys.argv[sys.argv.index("--") + 1]]()
