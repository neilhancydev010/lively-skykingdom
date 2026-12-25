"""Bounce light. The EEVEE choices that were compared, named for what they really are:
off     no bounce at all: sun and sky only
fast    fast GI: horizon scan of the depth buffer (a screen-space approximation; sees only what the camera sees)
screen  screen-space ray tracing at half size, light probes for rays that leave the picture
full    the same at full size, without the fast GI shortcut
probe   rays answered by light probes only
volume  screen + a baked light-probe volume over the foreground
None of these is path tracing. Cycles path tracing is used once, as a still reference."""
import bpy

METHODS = ("off", "fast", "screen", "full", "probe", "volume")


def setup(sc, method):
    e = sc.eevee
    e.use_raytracing = method != "off"
    if method == "off":
        return
    e.ray_tracing_method = "PROBE" if method == "probe" else "SCREEN"
    o = e.ray_tracing_options
    o.resolution_scale = "1" if method == "full" else "2"
    o.use_denoise = True
    o.trace_max_roughness = 1.0 if method in ("full", "screen", "volume") else .1
    e.use_fast_gi = method != "full"
    e.fast_gi_method = "GLOBAL_ILLUMINATION"
    e.fast_gi_ray_count, e.fast_gi_step_count, e.fast_gi_distance = 3, 12, 0
    e.fast_gi_thickness_near = .6                        # relief sheets are thin; treat them as solid for about their real depth
    if method == "volume":
        probe_volume(sc)


def probe_volume(sc):
    """A small grid of light probes over bank, pool and flowers. Baked once: static, so it cannot flicker."""
    if "RIG_Probes" in bpy.data.objects:
        return
    p = bpy.data.lightprobes.new("RIG_Probes", "VOLUME")
    p.resolution_x, p.resolution_y, p.resolution_z = 10, 12, 5
    p.surfel_density = 6
    o = bpy.data.objects.new("RIG_Probes", p)
    o.location, o.scale = (-1, 13, 2.2), (9, 10, 3.2)
    sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.lightprobe_cache_bake(subset="ALL")
