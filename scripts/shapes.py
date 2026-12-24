"""Blender side: small mesh and material helpers shared by stage.py and people.py."""
import math

import bmesh
import bpy

MATS = {}


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def mat(color, rough=.65, glow=0, metal=0):
    key = (color, rough, glow, metal)
    if key not in MATS:
        m = bpy.data.materials.new(color)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = rgb(color)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if glow:
            b.inputs["Emission Color"].default_value = rgb(color)
            b.inputs["Emission Strength"].default_value = glow
        MATS[key] = m
    return MATS[key]


def add(name, mesh, material, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=True):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    if material:
        mesh.materials.append(material)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return o


def shape(make, move=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    make(bm)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    bmesh.ops.translate(bm, vec=move, verts=bm.verts)
    me = bpy.data.meshes.new("m")
    bm.to_mesh(me)
    bm.free()
    return me


def box(size, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bevel=.03, move=(0, 0, 0)):
    o = add("box", shape(lambda b: bmesh.ops.create_cube(b, size=1), move, size), m, loc, rot, parent)
    if bevel:
        mod = o.modifiers.new("b", "BEVEL")
        mod.width, mod.segments, mod.harden_normals = min(bevel, min(size) * .49), 3, True
    else:
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
    return o


def cone(r1, r2, h, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, n=24, move=(0, 0, 0), scale=(1, 1, 1), smooth=None):
    return add("cone", shape(lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=n, radius1=r1, radius2=r2, depth=h),
                             move, scale), m, loc, rot, parent, smooth=n > 8 if smooth is None else smooth)


def ball(r, m, loc=(0, 0, 0), parent=None, scale=(1, 1, 1), rot=(0, 0, 0), n=20):
    return add("ball", shape(lambda b: bmesh.ops.create_uvsphere(b, u_segments=n, v_segments=max(6, n // 2), radius=r),
                             (0, 0, 0), scale), m, loc, rot, parent)


def ring(R, r, m, loc=(0, 0, 0), parent=None, scale=(1, 1, 1), rot=(0, 0, 0)):
    N, K = 28, 10
    v = [((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))
         for a in (i * math.tau / N for i in range(N)) for b in (j * math.tau / K for j in range(K))]
    f = [(i * K + j, (i + 1) % N * K + j, (i + 1) % N * K + (j + 1) % K, i * K + (j + 1) % K) for i in range(N) for j in range(K)]
    me = bpy.data.meshes.new("ring")
    me.from_pydata([(x * scale[0], y * scale[1], z * scale[2]) for x, y, z in v], [], f)
    return add("ring", me, m, loc, rot, parent)


def empty(loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("pivot", None)
    bpy.context.collection.objects.link(o)
    o.location, o.parent = loc, parent
    return o
