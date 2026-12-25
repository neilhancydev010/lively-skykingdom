"""The light rig: a second scene, LIGHT_RIG, holding solid copies of the hidden receiver shapes, the one locked sun and the sky.
The visible picture never sees these shapes. The rig answers one question: where would this sun and sky put light and shade?"""
import math

import bpy
from mathutils import Vector

from light_config import *

D = bpy.data


def sun_direction(cam):
    """Unit vector towards the painted sun."""
    hor = cam.data.shift_y * W + H / 2
    return Vector(((SUN_PX[0] - W / 2) / F, 1.0, (hor - SUN_PX[1]) / F)).normalized()


def build(cam):
    import shadow_system
    sc = D.scenes.new("LIGHT_RIG")
    main = D.scenes["Scene"] if "Scene" in D.scenes else next(s for s in D.scenes if s != sc)
    sc.camera = cam
    r = sc.render
    r.engine = main.render.engine
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.fps, sc.frame_start, sc.frame_end = 30, 1, 150
    r.filter_size = 1.0
    sc.view_settings.view_transform = "Raw"
    sc.world = world()
    col = D.collections.new("LIGHT_RIG_Shapes")
    sc.collection.children.link(col)
    for n, cast in CASTS.items():
        o = D.objects[f"PROXY_{n}"].copy()
        o.name = f"RIG_{n}"
        o.hide_render = False
        o.visible_shadow = cast
        col.objects.link(o)
        shadow_system.moving_material(o, n)
    lamp = D.lights.new("RIG_Sun", "SUN")
    lamp.energy, lamp.color, lamp.angle = 4.0, SUN_COLOR, math.radians(SUN_ANGLE)
    lamp.use_shadow = True
    s = D.objects.new("RIG_Sun", lamp)
    s.rotation_euler = sun_direction(cam).to_track_quat("Z", "Y").to_euler()
    lc = D.collections.new("LIGHT_RIG_Lights")
    sc.collection.children.link(lc)
    lc.objects.link(s)
    lc.objects.link(cam)
    return sc


def world():
    """Sky light: blue above, warm haze round the sun, dim blue-green valley below."""
    w = D.worlds.new("RIG_Sky")
    if not w.node_tree:
        w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    co, sp, ra = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    bg, out = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1, 1
    e = ra.color_ramp.elements
    e[0].position, e[0].color = 0.0, (.16, .21, .25, 1)
    e[1].position, e[1].color = 1.0, (.20, .36, .62, 1)
    for p, c in ((.47, (.34, .40, .46, 1)), (.53, (.66, .62, .60, 1))):
        q = e.new(p)
        q.color = c
    nt.links.new(co.outputs["Generated"], sp.inputs[0])
    nt.links.new(sp.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], ra.inputs[0])
    nt.links.new(ra.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w
