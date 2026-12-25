"""Who casts, and how casters move. Leaves of the tree move with their mesh; other plants move by the same shifted coordinate that
moves their picture in Phase 5, so a shadow can never drift away from the plant that makes it."""
import bpy

from light_config import *


def moving_material(o, name):
    m = o.data.materials[0].copy()
    m.name = f"RIG_{name}"
    o.data = o.data.copy()
    o.data.materials[0] = m
    m.use_transparent_shadow = True
    if name not in MOVING:
        return
    nt = m.node_tree
    alpha = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and "layers/" in n.image.filepath)
    coord = alpha.inputs[0].links[0].from_socket
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = bpy.data.node_groups[f"VEG_Move_{name}"]
    g.inputs["Strength"].default_value = 1
    users = [l.to_socket for l in coord.links]
    nt.links.new(coord, g.inputs["Coord"])
    for s in users:
        nt.links.new(g.outputs["Coord"], s)


def quality(sc, final=True):
    e = sc.eevee
    e.use_shadows = True
    e.shadow_ray_count = 3 if final else 1
    e.shadow_step_count = 12
    e.shadow_resolution_scale = 1.0
