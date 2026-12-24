#!/usr/bin/env python3
"""Workbench for the sculpted hair in library/hair/. Pictures go to projects/preview/.

  .venv/bin/python scripts/hairlab.py look <name>            six views on the rig + measured checks (about 10 s). Add --clay to judge shape, --light for the game version
  .venv/bin/python scripts/hairlab.py save <name>            write <name>.blend, r15_with_<name>.blend and <name>_preview.png to library/hair/, and test that the hair follows the head
  .venv/bin/python scripts/hairlab.py show <name> --on teacher [--color "#7D695D"] [--streak "#A08878"] [--tip "#8E8E92"] [--without glasses] [--act run]   small render on a cast member
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAIR, OUT = os.path.join(ROOT, "library", "hair"), os.path.join(ROOT, "projects", "preview")
RIG = os.path.join(ROOT, "library", "rig", "r15.blend")
VIEWS = [(90, 6), (130, 12), (50, 12), (180, 8), (270, 8), (78, 52)]  # front, three-quarter twice, side, back, top
SIZE = 520


# ---------- inside Blender ----------
def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def check(ob, light):
    """Measured, not judged: is the scalp covered, are the eyes free, does anything cut into the body, is the light version light."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    head = bpy.data.objects["Head"]
    pts = [light.location + v.co for v in light.data.vertices]
    thin = BVHTree.FromPolygons(pts, [tuple(p.vertices) for p in light.data.polygons])
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    tree = BVHTree.FromPolygons(pts, [tuple(p.vertices) for p in ob.data.polygons])
    bare, seen, poke = {}, 0, 0
    turn = head.matrix_world.to_3x3()
    for v in head.data.vertices:
        p, n = head.matrix_world @ v.co, (turn @ v.normal).normalized()
        a = math.degrees(math.atan2(p.y, p.x)) % 360
        limit = 4.95 if 35 < a < 145 else 4.15 if 215 < a < 325 else 4.45
        if p.z < limit:
            continue
        seen += 1
        poke += thin.ray_cast(p + n * .001, n, 1.5)[0] is None
        if tree.ray_cast(p + n * .005, n, 1.5)[0] is None:
            place = "top" if p.z > 5.05 else "front" if 35 < a < 145 else "back" if 215 < a < 325 else "right side" if a < 35 or a > 325 else "left side"
            bare[place] = bare.get(place, 0) + 1
    print("CHECK scalp: " + ("covered" if not bare else "BARE at " + ", ".join("{} ({} of {} points)".format(k, n, seen) for k, n in bare.items())))
    for name, sign in (("right", 1), ("left", -1)):
        spots = [(sign * (.10 + .36 * i / 11), 4.26 + .24 * j / 7) for i in range(12) for j in range(8)]
        hidden = sum(tree.ray_cast(Vector((x, math.sqrt(.36 - x * x) + .005, z)), Vector((0, 1, 0)), 3)[0] is not None for x, z in spots)
        print("CHECK {} eye: {:.0f}% covered from the front".format(name, 100 * hidden / len(spots)))
    cut = [p for p in pts if p.z < 3.97 and (abs(p.x) < 1 and abs(p.y) < .5 or 1 <= abs(p.x) < 2 and abs(p.y) < .5 and p.z < 3.92)]
    if cut:
        p = max(cut, key=lambda p: .5 - abs(p.y))
        print("CHECK body: {} points cut into it, worst at angle {:.0f}, down {:.2f}".format(len(cut), math.degrees(math.atan2(p.y, p.x)) % 360, 1 + (4.65 - p.z) / .72))
    else:
        print("CHECK body: free")
    n = tris(light)
    # skin that pokes through the light version: look at the middle of the head's faces near a close-cut layer, too
    for f in head.data.polygons:
        p, d = head.matrix_world @ f.center, (turn @ f.normal).normalized()
        poke += tree.ray_cast(p + d * .001, d, .08)[0] is not None and thin.ray_cast(p + d * .001, d, 1.5)[0] is None
    print("CHECK light version, scalp: " + ("covered" if not poke else "skin shows at {} points".format(poke)))
    print("CHECK light version: {} triangles{}".format(n, "" if n < 4000 else ", TOO MANY (limit 4000)"))
    print("CHECK full version: {} triangles, {:.2f} wide, {:.2f} deep, z {:.2f} to {:.2f}".format(tris(ob), *(max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 1)), min(p.z for p in pts), max(p.z for p in pts)))


def studio(ob, clay, out):
    import bpy
    from mathutils import Vector
    sc = bpy.context.scene

    def plain(name, color, rough=.8):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), rough
        return m, b
    skin, cloth = plain("skin", (.75, .5, .34))[0], plain("cloth", (.42, .43, .46))[0]
    for o in list(bpy.data.objects):
        if o.name.startswith("WGT") or o.type == "ARMATURE":
            o.hide_render = True
        elif o.type == "MESH" and o.parent:
            o.data.materials.clear()
            o.data.materials.append(skin if o.name == "Head" else cloth)
    if clay:
        ob.active_material.node_tree.nodes["HAIR COLOR"].outputs[0].default_value = (.4, .4, .42, 1)
        if "TIP COLOR" in ob.active_material.node_tree.nodes:
            ob.active_material.node_tree.nodes["TIP COLOR"].outputs[0].default_value = (.4, .4, .42, 1)
    # one of the library's faces, laid on the head
    v = [(x, math.sqrt(max(0, .603 ** 2 - x * x)), 3.86 + .9 * j) for x in (.6 - 1.2 * i / 24 for i in range(25)) for j in (0, 1)]
    me = bpy.data.meshes.new("face")
    me.from_pydata(v, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(24)])
    uv = me.uv_layers.new()
    for c in me.loops:
        uv.data[c.index].uv = (c.vertex_index // 2 / 24, c.vertex_index % 2)
    m, b = plain("face", (0, 0, 0))
    im = m.node_tree.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(os.path.join(ROOT, "library", "faces", "art", "faces", "dark", "calm.png"))
    m.node_tree.links.new(im.outputs[0], b.inputs["Base Color"])
    m.node_tree.links.new(im.outputs[1], b.inputs["Alpha"])
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("face", me))

    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.07, .073, .078, 1), 1
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.lens = cam, 70
    zs = [(ob.matrix_world @ Vector(c)).z for c in ob.bound_box]
    low, high = min(min(zs), 3.8), max(zs)
    far = max(5.6, (high - low + .35) * 70 / 36)
    for at, power, wide in ((-3, 4, -2), 420, 2.5), ((4, 1, -3), 150, 2), ((0, 5, -far - 3), 380, 2):
        l = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA"))
        l.data.energy, l.data.size, l.parent, l.location = power * .8 * (far / 5.6) ** 1.5, wide, cam, at
        l.rotation_euler = (Vector((0, 0, -far)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(l)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.view_settings.view_transform = "Standard"
    sc.eevee.taa_render_samples = 16
    for i, (a, e) in enumerate(VIEWS):
        a, e = math.radians(a), math.radians(e)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        cam.location, cam.rotation_euler = Vector((0, 0, (low + high) / 2)) + d * far, (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "{}{}.png".format(out, i)
        bpy.ops.render.render(write_still=True)


def inside(job, name, flags):
    import importlib

    import bpy
    sys.dont_write_bytecode = True
    sys.path.insert(0, HAIR)
    clumps, style = importlib.import_module("clumps"), importlib.import_module("build_" + name)
    if job == "save":
        clumps.save(style, os.path.join(HAIR, name + ".blend"))
        clumps.fit(style, RIG, os.path.join(HAIR, "r15_with_{}.blend".format(name)))
        ob, head, rig = bpy.data.objects[style.NAME], bpy.data.objects["Head"], bpy.data.objects["Roblox_R15"]
        bpy.context.view_layer.update()
        at, before = ob.matrix_world.translation.copy(), head.matrix_world.inverted() @ ob.matrix_world
        b = rig.pose.bones["HEAD"]
        b.rotation_mode, b.rotation_euler = "XYZ", (.3, .6, .15)
        bpy.context.view_layer.update()
        after = head.matrix_world.inverted() @ ob.matrix_world
        drift = max(abs(before[i][j] - after[i][j]) for i in range(4) for j in range(4))
        turned = math.degrees(ob.matrix_world.to_euler().z)
        ok = drift < 1e-4 and abs(turned) > 20 and (at.xy.length + abs(at.z - 4.5)) < 1e-3
        print("CHECK follows the head: {} (turned {:.0f} degrees, drift {:.6f})".format("yes" if ok else "NO", turned, drift))
    clumps.open_rig(RIG)
    ob, light = clumps.build(style), clumps.build(style, True)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    check(ob, light)
    if "--light" in flags:
        bpy.context.scene.collection.objects.unlink(ob)
        ob = light
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
    studio(ob, "--clay" in flags, os.path.join(OUT, "_hair_" + name))


# ---------- outside ----------
def main(args):
    import subprocess

    from PIL import Image

    import lib
    import make
    import preview
    if len(args) < 2 or args[0] not in ("look", "save", "show"):
        sys.exit(__doc__)
    job, name, flags = args[0], args[1], args[2:]
    if name not in lib.sculpted():
        sys.exit("STOP: no library/hair/build_{}.py. There is: {}".format(name, ", ".join(lib.sculpted())))
    os.makedirs(OUT, exist_ok=True)
    if job == "show":
        opt = dict(zip(flags[::2], flags[1::2]))
        who = opt.get("--on", "star_girl")
        color = opt.get("--color") or lib.resolve(who)["hair"][1]
        extra = {k: opt["--" + k] for k in ("streak", "tip") if "--" + k in opt}
        cfg = {"hair": [name, color, "", extra], "without": opt.get("--without", "").split(",")}
        tall = max(1, lib.resolve(who).get("size", 1))
        cam = {"size": "full", "height": 2.1 * tall, "z": 1.35 * tall}
        if "--act" in opt:  # in motion: three moments from the side
            preview.shoot([["", who, {**cfg, "act": opt["--act"]}, dict(cam, height=2.6 * tall, z=1.2 * tall, angle=60), [.2, .5, .8]]], [400, 460], "hair_{}_{}".format(name, opt["--act"]), 3)
            return
        preview.shoot([["", who, cfg, dict(cam, angle=g), [.3]] for g in (16, 70, 180)], [400, 460], "hair_{}_on_{}".format(name, who), 3)
        return
    run = subprocess.run([make.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", *args], capture_output=True, text=True)
    if run.returncode:
        sys.exit("STOP: Blender failed\n" + (run.stdout + run.stderr)[-2500:])
    print("\n".join(l[6:] for l in run.stdout.splitlines() if l.startswith("CHECK ")))
    if job in ("look", "save"):
        sheet = Image.new("RGB", (SIZE * 3, SIZE * 2))
        for i in range(6):
            f = os.path.join(OUT, "_hair_{}{}.png".format(name, i))
            sheet.paste(Image.open(f).convert("RGB"), (i % 3 * SIZE, i // 3 * SIZE))
            os.remove(f)
        out = os.path.join(HAIR, name + "_preview.png") if job == "save" else os.path.join(OUT, "hair_{}.jpg".format(name))
        sheet.save(out, quality=90)
        print(out)


if __name__ == "__main__":
    if "bpy" in sys.modules or "--" in sys.argv:
        inside(*(sys.argv[sys.argv.index("--") + 1:][:2]), sys.argv[sys.argv.index("--") + 3:])
    else:
        main(sys.argv[1:])
