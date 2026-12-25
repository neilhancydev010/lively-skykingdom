"""Time EEVEE and Cycles on a stand-in scene (displaced ground, leaf-like cards, glossy pool, fog).

blender -b --factory-startup --python-exit-code 1 -P scripts/tests/bench_engines.py -- OUTDIR
Numbers compare settings; the finished scene will differ. Run with nothing else rendering.
"""
import math, pathlib, random, sys, time
import bpy

out = pathlib.Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def mat(name, color, rough, bump=0):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 12
        k = nt.nodes.new("ShaderNodeBump"); k.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs[0], k.inputs["Height"]); nt.links.new(k.outputs[0], b.inputs["Normal"])
    return m


bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=20)
g = bpy.context.object
tex = bpy.data.textures.new("d", "CLOUDS"); tex.noise_scale = 2
d = g.modifiers.new("d", "DISPLACE"); d.texture = tex; d.strength = 2.5
g.data.materials.append(mat("rock", (.2, .18, .15), .8, .5))
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, .1))
bpy.context.object.data.materials.append(mat("water", (.02, .05, .06), .08, .05))
random.seed(1)
v, f = [], []
for i in range(20000):
    x, y, z = random.uniform(-6, 6), random.uniform(-4, 6), random.uniform(1.5, 5)
    a = random.uniform(0, math.pi); c, s = .06 * math.cos(a), .06 * math.sin(a)
    n = len(v); v += [(x-c, y-s, z-.05), (x+c, y+s, z-.05), (x+c, y+s, z+.05), (x-c, y-s, z+.05)]
    f.append((n, n+1, n+2, n+3))
me = bpy.data.meshes.new("leaves"); me.from_pydata(v, [], f)
me.materials.append(mat("leaf", (.08, .2, .03), .5))
sc.collection.objects.link(bpy.data.objects.new("leaves", me))
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4; sun.data.angle = .02; sun.rotation_euler = (1.1, 0, -.8); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.location = (0, -13, 4); cam.rotation_euler = (1.4, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
bpy.ops.mesh.primitive_cube_add(size=30)
fog = bpy.context.object
fm = bpy.data.materials.new("fog")
if not fm.node_tree:
    fm.use_nodes = True
fm.node_tree.nodes.clear()
vs = fm.node_tree.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = .02
fo = fm.node_tree.nodes.new("ShaderNodeOutputMaterial"); fm.node_tree.links.new(vs.outputs[0], fo.inputs["Volume"])
fog.data.materials.append(fm)

sc.render.resolution_x, sc.render.resolution_y = 1920, 1080


def run(label, engine, samples, pct=100, rt=False, vol=False):
    sc.render.engine = engine
    sc.render.resolution_percentage = pct
    fog.hide_render = not vol
    if engine == "CYCLES":
        sc.cycles.device = "CPU"; sc.cycles.samples = samples
        sc.cycles.use_denoising = False
    else:
        sc.eevee.taa_render_samples = samples; sc.eevee.use_raytracing = rt
    sc.render.filepath = str(out / (label.replace(" ", "_") + ".png"))
    t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
    print("BENCH %-34s %6.1f s" % (label, dt), flush=True)


E = "BLENDER_EEVEE"
# The first use of a setting compiles shaders, so each EEVEE setting runs three times.
for label, kw in (("eevee 32", {}), ("eevee 32 raytracing", {"rt": True}),
                  ("eevee 32 volume", {"vol": True}),
                  ("eevee 32 raytracing volume", {"rt": True, "vol": True})):
    for i in ("first", "again a", "again b"):
        run(label + " " + i, E, 32, **kw)
run("cycles 16 at 50pct", "CYCLES", 16, 50)
run("cycles 16 volume at 50pct", "CYCLES", 16, 50, vol=True)
