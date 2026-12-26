"""Blender side: builds and renders shots described in a job file. Run by make.py, never by hand.

  Blender -b --factory-startup -P scripts/stage.py -- job.json

Characters are built by people.py. Actor space: feet at z=0, facing -Y (towards an angle-0 camera).
"""
import json
import math
import os
import random
import sys
import warnings

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import held
import sets
import watch
from people import Actor
from shapes import MATS, add, ball, box, cone, empty, mat, rgb, ring

FPS = 30
warnings.filterwarnings("ignore", category=DeprecationWarning)


# ---------- places ----------
def cobble():
    m = bpy.data.materials.new("cobble")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    co = n.new("ShaderNodeTexCoord")
    edge, cell = n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeTexVoronoi")
    edge.feature = "DISTANCE_TO_EDGE"
    for v in (edge, cell):
        v.inputs["Scale"].default_value = 2.6
        l.new(co.outputs["Object"], v.inputs["Vector"])
    sep, tone, gap = n.new("ShaderNodeSeparateColor"), n.new("ShaderNodeValToRGB"), n.new("ShaderNodeValToRGB")
    l.new(cell.outputs["Color"], sep.inputs[0])
    l.new(sep.outputs[0], tone.inputs[0])
    tone.color_ramp.elements[0].color, tone.color_ramp.elements[1].color = rgb("#A08B76"), rgb("#CDB99C")
    gap.color_ramp.elements[0].position, gap.color_ramp.elements[1].position = .03, .10
    l.new(edge.outputs["Distance"], gap.inputs[0])
    mul = n.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    gap.color_ramp.elements[0].color = (.32, .28, .27, 1)
    l.new(tone.outputs[0], mul.inputs[0])
    l.new(gap.outputs[0], mul.inputs[1])
    l.new(mul.outputs[0], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .35
    l.new(gap.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .7
    return m


def prism(w, d, h, m, loc, parent):
    me = bpy.data.meshes.new("roof")
    x, y = w / 2, d / 2
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (0, -y, h), (-x, y, 0), (x, y, 0), (0, y, h)], [],
                   [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    return add("roof", me, m, loc, parent=parent, smooth=False)


def house(loc, yaw, r, night, wall, roof, stripes=0, winter=False):
    p = empty(loc)
    p.rotation_euler.z = yaw
    w, d, h = r.uniform(4.2, 5.2), 4.2, r.uniform(3.4, 5.4)
    wood, rh = mat("#5A3A28", .8), r.uniform(2.2, 3)
    box((w, d, h), mat(wall, .85), parent=p, move=(0, 0, h / 2), bevel=.05)
    prism(w * .98, d * .98, rh * .98, mat(wall, .85), (0, 0, h), p)
    sl = math.hypot(w / 2 + .35, rh + .2)
    ang = math.atan2(rh, w / 2)
    for s in (-1, 1):
        box((sl + .25, d + .9, .2), mat(roof, .75), (s * (w / 4 + .12), 0, h + rh / 2 - .02), (0, s * ang, 0), p, .05)
        for k in range(1, 5):
            f = k / 5 - .5
            box((.07, d + .92, .24 if not winter else .1), mat(roof, .9), (s * (w / 4 + .12) + f * sl * math.cos(ang), 0, h + rh / 2 - .02 - s * f * sl * math.sin(ang)), (0, s * ang, 0), p, .02)
        box((.2, .2, h), wood, (s * w / 2, -d / 2, h / 2), (0, 0, 0), p, .02)
    if winter:  # snow on the roof, lights under it, a wreath on the door
        for s in (-1, 1):
            box((sl + .1, d + .8, .2), mat(sets.SNOW, .9), (s * (w / 4 + .12) + s * .1, 0, h + rh / 2 + .13), (0, s * ang, 0), p, .08)
            for i in range(9):
                q = i / 8
                sets.bulb(p, (s * (w / 2 + .3) * (1 - q), -d / 2 - .5, h - .12 + rh * q), i, .075, 5 if night else 1.2)
        ring(.24, .08, mat("#2B7A50", .9), (-w * .22, -d / 2 - .16, 1.5), p, rot=(math.pi / 2, 0, 0))
        ball(.07, mat("#D8352E", .6), (-w * .22, -d / 2 - .24, 1.29), p)
    f = -d / 2
    for z in (.15, h * .5, h - .1):
        box((w + .1, .16, .18), wood, (0, f, z), (0, 0, 0), p, .02)
    for i in range(stripes):
        box((w + .05, d + .05, .2), mat(sets.YELLOW, .75), (0, 0, .42 + .3 * i), (0, 0, 0), p, 0)
    lit = mat("#FFB347", .4, 5) if night else mat("#8FC3DC", .15)
    box((1.05, .14, 2.0), mat("#7A4527", .7), (-w * .22, f - .03, 1.05), (0, 0, 0), p, .03)
    p["door"] = (-w * .22, f - .06, 1.05)
    box((1.3, .1, 2.2), wood, (-w * .22, f, 1.1), (0, 0, 0), p, .03)
    ball(.06, mat("#E8B93A", .3, 0, 1), (-w * .22 + .35, f - .13, 1.05), p)
    for x, z in ((w * .24, h * .27), (-w * .24, h * .74), (w * .24, h * .74)):
        box((.95, .1, 1.05), wood, (x, f - .02, z), (0, 0, 0), p, .02)
        box((.78, .1, .88), lit, (x, f - .05, z), (0, 0, 0), p, 0)
        box((.06, .1, .9), wood, (x, f - .08, z), (0, 0, 0), p, .01)
        box((.8, .1, .06), wood, (x, f - .08, z), (0, 0, 0), p, .01)
        for s in (-1, 1):
            box((.3, .08, 1.0), mat(roof, .8), (x + s * .64, f - .06, z), (0, 0, 0), p, .02)
        box((1, .25, .18), mat("#8A5A38"), (x, f - .18, z - .6), (0, 0, 0), p, .03)
        for i in range(5):
            ball(.09, mat(r.choice(["#E8505B", "#F7C948", "#F291B5"])), (x - .4 + i * .2, f - .2, z - .47), p, n=10)
    box((.55, .55, 1.5), mat("#8C5B4A", .9), (w * .25, .6, h + rh * .75), (0, 0, 0), p, .03)
    return p


def tree(loc, r, s=1, leaf="#5FA83C"):
    p = empty(loc)
    p.scale = [s] * 3
    cone(.2, .13, 1.6, mat("#6B4630", .9), (0, 0, .8), parent=p, n=8)
    for i in range(5):
        a = i * 1.35
        ball(.75 - .06 * i, mat(leaf, .85), (.5 * math.cos(a), .5 * math.sin(a), 1.9 + .26 * i), p, n=12)
    return p


def tower(night):
    p = empty((0, 13.5, 0))
    stone, trim, gold = mat("#B9A790", .85), mat("#7E6A58", .85), mat("#E3A021", .35, .12, .25)
    box((3.4, 3.4, 8), stone, parent=p, move=(0, 0, 4), bevel=.06)
    for z in (.3, 5.2, 8):
        box((3.8, 3.8, .4), trim, parent=p, move=(0, 0, z), bevel=.05)
    for x in (-1.4, 1.4):
        for y in (-1.4, 1.4):
            box((.55, .55, 3), stone, parent=p, move=(x, y, 9.5), bevel=.05)
    box((3.8, 3.8, .4), trim, parent=p, move=(0, 0, 11.1), bevel=.05)
    cone(3.0, 0, 3.2, mat("#7D3B4A", .7), (0, 0, 12.9), (0, 0, math.pi / 4), p, 4)
    box((1.5, .15, 2.6), mat("#5A3A28"), parent=p, move=(0, -1.72, 1.5), bevel=.05)
    seen = set(bpy.data.objects)
    cone(1.05, 1.05, .15, trim, (0, -1.75, 6.7), (math.pi / 2, 0, 0), p, 40)
    cone(.92, .92, .18, mat("#FFF3D0", .5, 2.0 if night else .1), (0, -1.77, 6.7), (math.pi / 2, 0, 0), p, 40)
    for a, l in ((0, .7), (-1.05, .5)):
        box((.08, .05, l), mat("#1A1012"), (0, -1.9, 6.7), (0, a, 0), p, .01, (0, 0, l / 2))
    for o in set(bpy.data.objects) - seen:
        o["clock"] = 1
    bell = empty((0, 0, 10.75), p)
    cone(.95, .42, 1.25, gold, (0, 0, -.85), parent=bell, n=32)
    ring(.92, .09, gold, (0, 0, -1.45), bell)
    ball(.42, gold, (0, 0, -.25), bell)
    ball(.17, trim, (0, 0, -1.6), bell)
    if night:
        lamp((0, 13.2, 9.6), 250, "#FFB85C", .6)
    return p, bell


def lamp(loc, power, color, radius=.15):
    l = bpy.data.lights.new("lamp", "POINT")
    l.energy, l.color, l.shadow_soft_size = power, rgb(color)[:3], radius
    l.use_shadow = False  # street lamps: a third of the render time, no visible difference
    o = bpy.data.objects.new("lamp", l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


EXIT = 115.7  # degrees: where the road leaves the winter town, between the tower and the houses


def town(light, striped=False, winter=False):
    """`striped`: the story town of The Yellow House, where every home shows how often its people ran."""
    night, r = light in ("night", "snow", "dusk", "tape", "xmas", "moonlit", "starry"), random.Random(4)
    disc = cone(16, 16, .2, mat("#E4ECF8", .95) if winter else cobble(), (0, 0, -.1), n=64)
    cone(120, 120, .2, mat("#6FA544" if light != "snow" and not winter else "#DDE8F2", .95), (0, 0, -.16), n=48)
    walls = ["#F1DDB8", "#E9C6A0", "#D9E0D2", "#F0D2C0", "#E6DCC6"]
    roofs = ["#B5483A", "#3F6E8C", "#8A5A9E", "#C77B30", "#4C7D5A"]
    homes = []
    for i in range(14):
        a = math.radians(90 + 25.7 * i)
        if i == 0:
            continue
        homes.append(house((13.6 * math.cos(a), 13.6 * math.sin(a), 0), a - math.pi / 2, r, night, walls[i % 5], roofs[(i * 2) % 5], [1, 3, 0, 2, 1, 4, 2][i % 7] if striped else 0, winter))
        if winter and i == 1:  # the road goes here
            for o in [*homes[-1].children_recursive, homes.pop()]:
                bpy.data.objects.remove(o)
    if winter:
        c, q = math.cos(math.radians(EXIT)), math.sin(math.radians(EXIT))
        sets.road((3.6 * c, 3.6 * q), (75 * c, 75 * q), pines=16)
    tw, bell = tower(night)
    homes.append(tw)
    for i in range(7):
        a = math.radians(38 + 51.4 * i)
        x, y = 8.6 * math.cos(a), 8.6 * math.sin(a)
        p = empty((x, y, 0))
        iron = mat("#2A2530", .5)
        cone(.16, .1, .4, iron, (0, 0, .2), parent=p, n=10)
        cone(.055, .055, 2.7, iron, (0, 0, 1.5), parent=p, n=10)
        box((.36, .36, .46), mat("#FFC568", .4, 9 if night else .3), (0, 0, 3.05), parent=p, bevel=.05)
        cone(.34, .04, .24, iron, (0, 0, 3.4), parent=p, n=4)
        homes.append(p)
        if night:
            lamp((x * .96, y * .96, 2.9), 170, "#FF9A3C", .2)
    for i in range(6):
        a = math.radians(64 + 60 * i + (10 if winter and i == 1 else 0))  # one tree steps aside for the road
        homes.append(sets.pine((10.2 * math.cos(a), 10.2 * math.sin(a), 0), 1 + .3 * r.random()) if winter else tree((10.2 * math.cos(a), 10.2 * math.sin(a), 0), r, .9 + .3 * r.random(), "#5FA83C" if light != "snow" else "#E4EEF6"))
        b = math.radians(12 + 60 * i + (8 if winter and i == 2 else 0))
        q = empty((9.6 * math.cos(b), 9.6 * math.sin(b), 0))
        for k in range(2 + i % 2):
            box((.8, .8, .8), mat("#A9713F", .85), (.95 * (k % 2), .2 * k, .4 + .8 * (k // 2)), (0, 0, .3 * k), q, .04)
        homes.append(q)
    return {"homes": homes, "bell": bell, "ground": disc}


def field(light, bare=False):
    """`bare` (place "farm"): no grass or flowers, so a `wheat` prop can cover the ground."""
    r = random.Random(8)
    cone(200, 200, .2, mat("#8FBF4A", .95), (0, 0, -.1), n=48)
    for i in range(7):
        ball(14, mat("#7FB04A", .95), (-60 + 20 * i, 62 + 6 * (i % 2), -7), scale=(1.6, 1, .8), n=32)
    me = bpy.data.meshes.new("grass")
    v, f = [], []
    for i in range(0 if bare else 9000):
        a, q = r.uniform(0, math.tau), 1.1 + 26 * r.random() ** 1.4
        x, y, h, b = q * math.cos(a), q * math.sin(a), r.uniform(.1, .3), r.uniform(0, 3)
        dx, dy = .025 * math.cos(b), .025 * math.sin(b)
        n = len(v)
        v += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + r.uniform(-.08, .08), y + r.uniform(-.08, .08), h)]
        f.append((n, n + 1, n + 2))
    me.from_pydata(v, [], f)
    add("grass", me, mat("#A8D05A", .9), smooth=False)
    for i in range(0 if bare else 160):
        a, q = r.uniform(0, math.tau), 1.5 + 14 * r.random()
        if q * math.sin(a) > -2:
            ball(.05, mat(r.choice(["#FFFFFF", "#FFD94A", "#FF8FA8"]), .8, .2), (q * math.cos(a), q * math.sin(a), r.uniform(.15, .3)), n=8)
    tree((3.4, 6, 0), r, 1.9, "#F2A7BE")
    tree((-6, 11, 0), r, 1.6, "#EFC04A")
    return {"homes": [], "bell": None}


# ---------- light ----------
LIGHT = {  # horizon, sky top, world strength, sun colour, sun power, sun elevation, sun azimuth, key colour, key power, rim colour, rim power
    "day":   ("#BFE4FA", "#1F78DC", .85, "#FFEBC4", 4.2, 46, 38, "#FFF6E8", .5, "#FFFFFF", .8),
    "dusk":  ("#F08A5A", "#3B2A66", .55, "#FF9A5C", 2.2, 14, 60, "#FFC79A", 1.0, "#FF8A50", 1.6),
    "night": ("#27408A", "#070B26", .7, "#6C8CFF", 1.1, 42, 215, "#FFC797", 1.9, "#5E8BFF", 2.6),
    "snow":  ("#6E8FC0", "#223058", .7, "#A9C4FF", 1.0, 40, 200, "#FFDCBC", 1.5, "#8FB4FF", 2.0),
    "lamp":  ("#3A2620", "#1C1218", .75, "#FFC98A", .9, 50, 20, "#FFD9A8", 1.5, "#8FA0FF", 1.0),
    "tape":  ("#2F7A55", "#0A2418", .62, "#B4FFD0", 1.3, 40, 200, "#D2FFE0", 1.5, "#7CFFB4", 1.6),  # night vision: a home video
    "fire":  ("#7A2A12", "#1A0B12", .75, "#FF7A30", 1.6, 30, 200, "#FFB070", 1.7, "#FF5A1E", 3.2),
    "xmas":  ("#4A5FA8", "#141A44", .8, "#9DB4FF", 1.2, 42, 200, "#FFD2A0", 1.7, "#7FA2FF", 2.2),  # a cosy winter evening
    "moonlit": ("#3A55A8", "#0D1338", .85, "#8CA6FF", 1.4, 42, 215, "#FFD0A4", 2.5, "#6E95FF", 2.8),  # night, with faces easier to read
    "starry": ("#3A55A8", "#0D1338", .85, "#8CA6FF", 1.4, 42, 215, "#FFD0A4", 2.5, "#6E95FF", 2.8),  # the same without its small moon (for a `moon` prop)
    "abyss": ("#101840", "#070B26", .8, "#7F9BFF", 1.4, 50, 200, "#FFD2A8", 1.9, "#6E92FF", 3.0),  # over the cliff: dark below
    "white": ("#FFFFFF", "#EAF8FF", 1.0, "#FFFFFF", 1.6, 60, 30, "#FFF6E8", .5, "#FFFFFF", .8),  # inside the light (place void)
    "dawn":  ("#FFE3A8", "#7FC4F0", .85, "#FFDCA0", 3.6, 24, 25, "#FFF0DC", .9, "#FFE0A0", 1.6),
}


def lights(name, cam_az, focus, scale):
    hz, top, ws, sc, sp, el, az, kc, kp, rc, rp = LIGHT[name]
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    bg = next(x for x in n if x.bl_idname == "ShaderNodeBackground")
    co, sep, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    l.new(co.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb(hz), rgb(top)
    ramp.color_ramp.elements[1].position = .55
    l.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = ws
    s = bpy.data.lights.new("sun", "SUN")
    s.energy, s.color, s.angle = sp, rgb(sc)[:3], math.radians(2)
    o = bpy.data.objects.new("sun", s)
    bpy.context.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el)
    way = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    out = []
    for color, power, off, up, dist, size in ((kc, kp, 40, 1.0, 3.2, 2.0), (rc, rp, 205, 1.6, 3.0, 1.2)):
        d = bpy.data.lights.new("area", "AREA")
        d.energy, d.color, d.size = power * 60 * scale ** 2, rgb(color)[:3], size * scale
        q = bpy.data.objects.new("area", d)
        bpy.context.collection.objects.link(q)
        b = math.radians(cam_az + off)
        v = Vector((math.sin(b), -math.cos(b), up / dist)) * dist * scale
        q.location = Vector(focus) + v
        out.append((q, v.copy()))
        q.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    r = random.Random(2)
    if name == "white":
        return out
    if name in ("day", "dawn"):
        c = mat("#FFFFFF", 1, .55)
        for i in range(16):
            a, q = r.uniform(0, math.tau), r.uniform(60, 95)
            for k in range(6):
                ball(r.uniform(4, 7), c, (q * math.cos(a) + k * 5 - 14, q * math.sin(a), r.uniform(26, 40) - abs(k - 2.5)), scale=(1.3, 1, .6), n=32)
    else:
        star = mat("#FFFFFF", 1, 6)
        me = bpy.data.meshes.new("stars")
        vs, fs = [], []
        for i in range(500):
            a, e = r.uniform(0, math.tau), r.uniform(.12, 1.4)
            p = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * 150
            t = p.to_track_quat("Z", "Y").to_matrix()
            z = r.uniform(.12, .38)
            k = len(vs)
            vs += [p + t @ Vector(q) * z for q in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0))]
            fs.append((k, k + 1, k + 2, k + 3))
        me.from_pydata(vs, [], fs)
        add("stars", me, star, smooth=False)
        if name not in ("abyss", "starry"):
            ball(7, mat("#FFF4D6", 1, 2.2), (-34, 110, 62), n=32)
    return out


# ---------- effects ----------
class Burst:
    """Glowing cubes left behind when someone vanishes."""
    def __init__(self, at, size, start, color="#8FE8FF", count=46):
        r = random.Random(3)
        self.start, self.bits = start, []
        for i in range(count):
            o = box((1, 1, 1), mat(color if i % 3 else "#FFFFFF", .5, 7), bevel=0)
            p = Vector((at[0] + r.uniform(-.3, .3) * size, at[1] + r.uniform(-.2, .2) * size, r.uniform(.1, 1.8) * size))
            v = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(.2, 2.2))) * 1.3
            self.bits.append((o, p, v, r.uniform(.03, .1) * size, r.uniform(.5, 1.1)))

    def pose(self, t, u):
        for o, p, v, s, life in self.bits:
            k = t - self.start
            on = 0 <= k < life
            o.location = p + v * (1 - math.exp(-3 * max(0, k))) / 1.5 + Vector((0, 0, .5 * max(0, k) ** 2))
            o.scale = [max(.0001, s * (1 - k / life)) if on else .0001] * 3
            o.rotation_euler = (k * 5, k * 4, 0)

    def moving(self):
        return [b[0] for b in self.bits]


class Drift:
    """Snow, or slow glowing motes, as one falling sheet."""
    def __init__(self, focus, lens, color, speed, count, size, glow, low=-1):
        r, v, f = random.Random(5), [], []
        for i in range(count):
            p = Vector((r.uniform(-7, 7), r.uniform(-7, 7), r.uniform(low, 11)))
            here = p + Vector((focus[0], focus[1], 0))
            if any((here + Vector((.35 * math.sin(m * 1.1), 0, -speed * m)) - q).length_squared < 1.7 for m, q in lens):  # never fills the picture
                continue
            s = size * r.uniform(.5, 1.3)
            k = len(v)
            v += [p + Vector(q) * s for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
            f += [(k + a, k + b, k + c) for a in (0, 1) for b in (2, 3) for c in (4, 5)]
        me = bpy.data.meshes.new("drift")
        me.from_pydata(v, [], f)
        self.o = add("drift", me, mat(color, 1, glow), focus, smooth=False)
        self.o.visible_shadow = False
        self.at, self.speed = Vector((focus[0], focus[1], 0)), speed

    def pose(self, t, u):
        self.o.location = self.at + Vector((.35 * math.sin(t * 1.1), 0, -self.speed * t))

    def moving(self):
        return [self.o]


# ---------- camera ----------
SIZES = {"huge": (17, 5.5, 24), "wide": (8.6, 2.2, 28), "full": (3.3, 1.0, 38), "medium": (2.15, 1.3, 48), "close": (1.62, 1.54, 58), "extreme": (.84, 1.62, 70)}


HOW = {"whip": .37, "glide": 1.1}  # seconds a move between two framings takes; whip = 11 frames, as measured


def ease(k):
    """Starts and stops gently, fastest in the middle."""
    k = min(1, max(0, k))
    return k * k * k * (k * (6 * k - 15) + 10)


class Framing:
    """One place the camera settles: who it looks at, how close, from where, and its slow drift while it is there."""
    def __init__(self, cfg, actors, start):
        self.c, self.start = cfg, start
        self.h, self.z, self.lens = SIZES[cfg.get("size", "medium")]
        self.who = actors.get(cfg["on"]) if isinstance(cfg.get("on"), str) else None
        if self.who:
            self.h, self.z = self.h * self.who.size ** .8, self.z * self.who.size
        self.aim = None
        if self.who and cfg.get("size") in ("close", "extreme") and "z" not in cfg:
            self.who.pose(.1, 0)
            bpy.context.view_layer.update()
            eye = self.who.eyes() - Vector((0, 0, 0 if cfg["size"] == "extreme" else .09 * self.who.size))
            self.aim = eye - self.who.root.matrix_world.translation
        self.z, self.h = cfg.get("z", self.z), cfg.get("height", self.h)
        self.az = cfg.get("angle", 0)
        if cfg.get("move", "push") not in ("push", "pull", "orbit", "slide", "rise", "still"):
            sys.exit("Unknown camera move: " + cfg["move"])

    def focus(self, u):
        if self.who:
            p = self.who.place(u if self.c.get("follow", True) else 0)
            if self.aim:
                return Vector((p[0], p[1], 0)) + self.aim
        else:
            p = self.c.get("on", [0, 0])
        return Vector((p[0], p[1], self.z))

    def state(self, t, u):
        """Everything about the view that can be blended: point looked at, angle, tilt, height of the view, lens, sideways shift, focus."""
        c, v, move = self.c, self.c.get("speed", 8) / 100, self.c.get("move", "push")
        f, az, h, side = self.focus(u), self.az, self.h, 0
        t = max(0, t - self.start)
        t2 = t + (.12 * (1 - math.exp(-t * 14)) if self.start == 0 else 0)  # quick start after a cut, then settle
        if move == "push":
            h /= 1 + v * t2
        elif move == "pull":
            h *= 1 + v * t2
        elif move == "orbit":
            az += v * 100 * t2
            h /= 1 + .04 * t2
        elif move == "slide":
            side = v * self.h * (t2 - .4)
        elif move == "rise":
            f.z += v * self.h * t2
        return [f, az, c.get("tilt", 4), math.log(h), math.log(self.lens), side, 0 if self.aim or not self.who and self.h < 1.6 else .28, c.get("shake", .15), c.get("lift", .07)]


class Camera:
    """cam = a framing, plus "then": more framings the camera travels to without a cut."""
    def __init__(self, cfg, actors, dur=9):
        self.stops, now = [], {k: v for k, v in cfg.items() if k != "then"}
        self.moves = []
        for step in [None, *cfg.get("then", [])]:
            if step:
                if "size" in step or "on" in step:  # these belonged to the previous subject
                    spots = isinstance(now.get("on"), list) and isinstance(step.get("on", now["on"]), list)  # spot to spot: same height above the ground
                    gone = [*(() if spots else ("z",)), *(("height",) if "size" in step else ())]
                    now = {k: v for k, v in now.items() if k not in gone}
                now = {**now, **{k: v for k, v in step.items() if k not in ("when", "how")}}
            start = step["when"] * dur if step else 0
            how = step.get("how", "whip") if step else 0
            self.moves.append(HOW[how] if isinstance(how, str) else how)
            self.stops.append(Framing(now, actors, start))
        self.h, self.az = self.stops[0].h, self.stops[0].az
        d = bpy.data.cameras.new("cam")
        d.sensor_fit, d.sensor_height, d.clip_end, d.clip_start = "VERTICAL", 36, 400, .03
        near = [s.c.get("size", "medium") in ("medium", "close", "extreme") for s in self.stops]
        if any(near) and not cfg.get("sharp"):
            d.dof.use_dof, d.dof.aperture_fstop = True, .9 if cfg.get("size", "medium") == "medium" else .7
        self.o = bpy.data.objects.new("cam", d)
        bpy.context.collection.objects.link(self.o)
        bpy.context.scene.camera = self.o

    def view(self, t, u):
        now = self.stops[0].state(t, u)
        for s, long in zip(self.stops[1:], self.moves[1:]):
            k = ease((t - s.start) / long)
            if k > 0:
                now = [a + (b - a) * k for a, b in zip(now, s.state(t, u))]
        return now

    def focus(self, u, t=0):
        return self.view(t, u)[0]

    def side(self, t):
        """Where the lights belong: they stay put while the camera circles someone, and move along when it turns to someone else."""
        az = self.stops[0].az
        for a, b, long in zip(self.stops, self.stops[1:], self.moves[1:]):
            if a.c.get("on") != b.c.get("on"):
                az += (b.az - az) * ease((t - b.start) / long)
        return az

    def pose(self, t, u):
        f, az, tilt, h, lens, side, near, shake, lift = self.view(t, u)
        h, d = math.exp(h), self.o.data
        d.lens, d.shift_y = math.exp(lens), -lift
        dist = h * d.lens / 36
        a, e = math.radians(az), math.radians(tilt)
        way = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        right = Vector((math.cos(a), math.sin(a), 0))
        s = shake * .02 * h  # a hand-held float: two slow waves that never line up
        wob = right * s * (math.sin(t * 2.3) + .6 * math.sin(t * 5.1)) + Vector((0, 0, 1)) * s * (.8 * math.sin(t * 3.1 + 1) + .5 * math.sin(t * 6.7))
        self.o.location = f + way * dist + right * side + wob
        self.o.location.z = max(.12, self.o.location.z)
        look = self.o.location - (f + right * side + wob * .4)
        self.o.rotation_euler = look.to_track_quat("Z", "Y").to_euler("XYZ", self.o.rotation_euler)
        d.dof.focus_distance = max(.1, look.length - near)

    def moving(self):
        return [self.o]


class LightRig:
    def __init__(self, parts, cam):
        self.cam, self.az = cam, cam.side(0)
        self.parts = [(o, v, o.rotation_euler.to_matrix()) for o, v in parts]

    def pose(self, t, u):
        turn = Matrix.Rotation(math.radians(self.cam.side(t) - self.az), 3, "Z")
        for o, v, r in self.parts:
            o.location = self.cam.focus(u, t) + turn @ v
            o.rotation_euler = (turn @ r).to_euler("XYZ", o.rotation_euler)

    def moving(self):
        return [o for o, *_ in self.parts]


def save(s, actors):
    """Keep the finished scene as a .blend that opens looking through the shot's camera."""
    sc = bpy.context.scene
    sc.name = "shot {}".format(s["id"])
    sc.frame_start, sc.frame_end = 0, s["frames"] - 1
    sc.frame_set(0)
    for a in actors.values():
        a.arm.show_in_front = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.shading.type = "MATERIAL"
                space.shading.use_scene_lights = space.shading.use_scene_world = True
                space.overlay.show_extras = space.overlay.show_relationship_lines = False
    bpy.ops.wm.save_as_mainfile(filepath=s["save"], compress=True)
    print("SAVED", s["save"], flush=True)


def quality(sc, job):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = FPS
    w, h = job["size"]
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.eevee.taa_render_samples = job["samples"]
    sc.eevee.use_raytracing = False
    sc.eevee.shadow_ray_count = 2
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95
    sc.render.use_persistent_data = True


def studio(items, job):
    """Plain grey room for preview.py: one still per item."""
    for s in items:
        fresh({})
        sc = bpy.context.scene
        quality(sc, job)
        cone(60, 60, .2, mat("#8FA3B8", .95), (0, 0, -.1), n=48)
        actor = Actor(s["name"], s["cfg"], s.get("frames", 30))
        cam = Camera(dict(s["cam"], on=s["name"], move="still", shake=0), {s["name"]: actor})
        lights("day", cam.az, cam.focus(0), min(2.2, max(.8, cam.h / 2.2)))
        cam.pose(0, 0)
        cam.o.data.dof.use_dof = False
        for k, t in enumerate(s["times"]):
            actor.pose(t, 0)
            sc.render.filepath = "{}{}.jpg".format(s["out"], k)
            bpy.ops.render.render(write_still=True)


# ---------- one shot ----------
def fresh(s):
    MATS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=not s.get("save"))
    for o in list(bpy.data.objects):  # the normal start-up scene, needed for saving, comes with a cube
        bpy.data.objects.remove(o)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"


def shoot(s, job):
    fresh(s)
    sc = bpy.context.scene
    light, place = s.get("light", "day"), s.get("place", "town")
    world = {"town": town, "field": field, "farm": lambda l: field(l, True), "striped": lambda l: town(l, True), "winter": lambda l: town(l, False, True), **sets.ROOMS}[place](light)
    frames, dur = s["frames"], s["frames"] / FPS
    scenery = [o for o in bpy.data.objects if o.type == "MESH"] if any(c.get("drive") and c.get("path") for c in s.get("props", [])) else []
    actors, movers = {}, []
    for k, v in s.get("cast", {}).items():
        actors[k] = Actor(k, v, frames, actors)
    cam = Camera(s.get("cam", {}), actors, dur)
    f0 = cam.focus(0)
    follow = LightRig(lights(light, cam.az, f0, min(2.2, max(.8, cam.h / 2.2))), cam)
    things = [*actors.values(), cam, follow, *world.get("things", [])]
    for c in s.get("props", []):
        if c["kind"] == "sparks":
            things.append(Burst(c["at"], c.get("scale", 1), c.get("when", 0) * dur, "#FF9A2E", 60))
        else:
            before = set(bpy.data.objects) if scenery else ()
            things += sets.place(c, dur, light in ("night", "snow", "dusk", "lamp", "fire", "tape", "xmas", "abyss", "moonlit", "starry"))
            if scenery and c.get("drive") and c.get("path") and not any("tip" in x[2] for x in c["path"]):
                movers.append((c["kind"], [o for o in bpy.data.objects if o not in before]))
    lens = []  # where the camera is, all through the shot
    for k in range(int(dur * 8) + 2):
        cam.pose(min(dur, k / 8), min(1, k / 8 / dur))
        lens.append((k / 8, cam.o.location.copy()))
    cam.pose(0, 0)
    for a in actors.values():
        if a.cfg.get("vanish") is not None and a.cfg.get("puff", True):
            things.append(Burst(a.place(a.cfg["vanish"]), a.size, a.cfg["vanish"] * dur))
    fx = s.get("fx", [])
    if "snow" in fx:
        things.append(Drift(f0, lens, "#FFFFFF", 1.3, 1500, .017, .8))
    if "rush" in fx:  # falling: the snow flies upwards past us
        things.append(Drift((f0[0], f0[1], f0[2]), lens, "#FFFFFF", -8, 5200, .02, 1.2, low=-45))
    if "motes" in fx:
        things.append(Drift(f0, lens, "#FFE9A8", -.25, 320, .011, 6))
    if "embers" in fx:
        things.append(Drift(f0, lens, "#FF8A2A", -1.1, 420, .016, 9))
    if "confetti" in fx:
        for k, color in enumerate(("#E8505B", "#F7C948", "#37A6E6", "#8E6BD8")):
            things.append(Drift((f0[0] + .4 * k, f0[1] + .3 * k, f0[2]), lens, color, .7 + .12 * k, 170, .035, .3))
    if "tape" in fx:
        things.append(sets.Tape(cam, s.get("clock", "3:07 AM")))
    homes = world["homes"]
    gone = next((x for x in fx if x.startswith("noclock")), None)  # "noclock", "noclock:@word" (it pops off then) or "squareclock"
    if gone or "squareclock" in fx:
        old = [o for o in bpy.data.objects if o.get("clock")]
        q = empty((0, 11.72, 6.7))
        if gone:
            cone(1.0, 1.0, .06, mat("#6E6152", .95), (0, .03, 0), (math.pi / 2, 0, 0), q, 40)
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                cone(.06, .06, .12, mat("#2A2530", .5), (.75 * math.cos(a), -.04, .75 * math.sin(a)), (math.pi / 2, 0, 0), q, 10)
        else:
            sets.dial(q, 1.15, True)
        when = float(gone.split(":")[1]) if gone and ":" in gone else 0
        for o in old:
            things.append(sets.Shown(o, {"vanish": when, "dur": dur}))
    if "doors" in fx:  # every door in town turns yellow, one after the other
        for k, o in enumerate(x for x in homes if "door" in x):
            q = empty(o["door"], o)
            box((1.0, .1, 1.95), mat(sets.YELLOW, .6), parent=q, bevel=.02)
            things.append(sets.Shown(q, {"appear": .06 + .055 * (k * 5 % 13), "dur": dur}))
    if "haze" in fx:
        things.append(sets.Haze(cam, "#B4643A" if light == "fire" else "#6E6470"))
    quality(sc, job)
    picks = s.get("picks") or range(frames)
    sc.render.use_motion_blur = not s.get("picks")  # stills are posed one by one, so there is no movement to blur
    sc.render.motion_blur_shutter = job.get("shutter", .25)  # share of a frame the shutter is open; .22 measured
    for i in picks:
        t, u = i / FPS, i / max(1, frames - 1)
        for x in things:
            x.pose(t, u)
            if isinstance(x, Actor):
                x.keyframe(i)
                continue
            for o in x.moving():
                for path in ("location", "rotation_euler", "scale"):
                    o.keyframe_insert(path, frame=i)
                if o.type == "CAMERA":
                    o.data.dof.keyframe_insert("focus_distance", frame=i)
                    o.data.keyframe_insert("lens", frame=i)
                    o.data.keyframe_insert("shift_y", frame=i)
            if hasattr(x, "key"):
                x.key(i)
        if world["bell"] and "bell" in fx:
            world["bell"].rotation_euler.x = .55 * math.sin(t * 5.5) * math.exp(-t * .15)
            world["bell"].keyframe_insert("rotation_euler", frame=i)
        if "collapse" in fx:
            for k, o in enumerate(homes):
                q = min(1, max(0, (u - .08 - .035 * (k * 7 % len(homes)) / len(homes) * 10) / .3))
                o.scale = [1, 1, max(.0001, 1 - q * q)]
                o.location.z = -.02 - 2 * q
                o.keyframe_insert("scale", frame=i)
                o.keyframe_insert("location", frame=i)
    if s.get("save"):
        save(s, actors)
        return
    print("\n".join(held.check(s, actors, picks, cam)), flush=True)
    if job.get("check"):
        print("\n".join(watch.check(s, actors, picks, cam, movers, scenery)), flush=True)
    if job.get("check"):
        return
    os.makedirs(s["dir"], exist_ok=True)
    for i in picks:
        out = os.path.join(s["dir"], "{:04d}.jpg".format(i))
        sc.frame_set(i)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
    if not s.get("picks"):
        open(os.path.join(s["dir"], "done"), "w").close()
    print("SHOT DONE", s["id"], flush=True)


if __name__ == "__main__":
    with open(sys.argv[sys.argv.index("--") + 1]) as f:
        JOB = json.load(f)
    if JOB.get("studio"):
        studio(JOB["studio"], JOB)
    for shot in JOB.get("shots", []):
        shoot(shot, JOB)
