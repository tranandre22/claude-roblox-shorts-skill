"""Blender side: builds and renders shots described in a job file. Run by make.py, never by hand.

  Blender -b --factory-startup -P scripts/stage.py -- job.json

Characters come from library/characters/cast.json. Actor space: feet at z=0, facing -Y (towards an angle-0 camera).
"""
import json
import math
import os
import random
import sys
import warnings

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
MATS = {}
warnings.filterwarnings("ignore", category=DeprecationWarning)


# ---------- small building blocks ----------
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


def flat(points, m, y, parent):
    """Flat drawing on the face plane; points are (x, z)."""
    me = bpy.data.meshes.new("flat")
    me.from_pydata([(x, y, z) for x, z in points], [], [list(range(len(points)))])
    o = add("flat", me, m, parent=parent, smooth=False)
    o.visible_shadow = False
    return o


def oval(cx, cz, w, h, n=28, a0=0, a1=math.tau):
    return [(cx + w * math.cos(a0 + (a1 - a0) * i / n), cz + h * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + (a1 - a0 < 6.2))]


def stroke(pts, w):
    up, dn = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dz) or 1
        k = w * (.55 + .45 * math.sin(math.pi * i / max(1, len(pts) - 1)))
        up.append((p[0] - dz / l * k, p[1] + dx / l * k))
        dn.append((p[0] + dz / l * k, p[1] - dx / l * k))
    return up + dn[::-1]


# ---------- faces: eye opening, lid cover, lid tilt, iris size, look x/z, brow height, brow tilt (+ = angry), mouth ----------
FACES = {
    "calm":     (1.0, .16, 0, 1.0, 0, 0, .0, 0, "line"),
    "happy":    (1.0, .05, 0, 1.1, 0, 0, .02, -.15, "grin"),
    "smile":    (1.0, .12, 0, 1.05, 0, 0, .01, -.12, "smile"),
    "sad":      (1.0, .28, -.35, 1.0, 0, -.012, .0, -.45, "frown"),
    "cry":      (1.0, .25, -.35, 1.1, 0, 0, .01, -.5, "wobble"),
    "scared":   (1.15, 0, 0, .62, 0, 0, .035, -.3, "wobble"),
    "shock":    (1.22, 0, 0, .5, 0, 0, .05, -.1, "open"),
    "angry":    (1.0, .25, .4, .85, 0, 0, -.02, .5, "frown"),
    "determined": (1.0, .22, .3, .95, 0, 0, -.015, .38, "line"),
    "suspicious": (1.0, .42, .12, .85, .02, 0, -.01, .2, "line"),
    "smug":     (1.0, .45, .1, .85, 0, 0, .0, .12, "smirk"),
    "side":     (1.05, .1, 0, .75, .034, 0, .02, -.1, "line"),
    "closed":   (0, 0, 0, 0, 0, 0, .0, -.1, "line"),
    "sneeze":   (0, 0, 0, 0, 0, 0, .03, -.4, "open"),
}


def face(head, spec, name, y):
    eo, lid, tilt, iris, lx, lz, by, bt, mouth = FACES[name]
    g = empty(parent=head)
    ink, white, skin = mat("#1A1012", .8), mat("#FFFFFF", .5, .45), mat(spec["skin"])
    for s in (-1, 1):
        cx, cz, w, h = s * .135, .285, .068, .092 * eo
        if eo == 0:
            flat(stroke([(cx + w * 1.05 * t, cz - .015 - .03 * (1 - t * t)) for t in [i / 8 - 1 for i in range(17)]], .011), ink, y - .004, g)
        else:
            flat(oval(cx, cz, w + .007, h + .007), ink, y - .002, g)
            flat(oval(cx, cz, w, h), white, y - .003, g)
            ix, iz, r = cx + lx - s * .008, cz + lz - .006, .05 * iris
            flat(oval(ix, iz, r, r * 1.3), mat(spec["iris"], .4, .12), y - .004, g)
            flat(oval(ix, iz, r * .58, r * .8), ink, y - .005, g)
            flat(oval(ix - r * .32, iz + r * .55, r * .3, r * .36), mat("#FFFFFF", .4, 1), y - .006, g)
            flat(oval(ix + r * .35, iz - r * .5, r * .15, r * .18), mat("#FFFFFF", .4, 1), y - .006, g)
            top = cz + h * (1 - 2 * lid)
            zl = lambda x: top + (x - cx) * s * tilt
            if lid > 0:
                a, b = cx - w - .012, cx + w + .012
                flat([(a, zl(a)), (b, zl(b)), (b, cz + h + .012), (a, cz + h + .012)], skin, y - .007, g)
            c = 0 if lid > .08 else .035
            flat(stroke([(cx + (w + .012) * t, zl(cx + (w + .012) * t) + (c * (1 - t * t) - c)) for t in [i / 8 - 1 for i in range(17)]], .013), ink, y - .008, g)
        bz = .425 + by
        flat(stroke([(cx + .08 * t, bz + .08 * t * s * bt + .012 * (1 - t * t)) for t in [i / 6 - 1 for i in range(13)]], .017), mat(spec["hair"], .8), y - .012, g)
    T = [i / 10 - 1 for i in range(21)]
    mz = .115
    if mouth == "open":
        flat(oval(0, mz, .045, .058), mat("#4A1218", .8), y - .004, g)
        flat(oval(0, mz - .026, .03, .022), mat("#D2606A", .8), y - .005, g)
    elif mouth == "grin":
        flat([(x * .09, mz + .03 + .008 * (1 - x * x)) for x in T] + oval(0, mz + .03, .09, .075, 20, 0, -math.pi), mat("#4A1218", .8), y - .004, g)
        flat([(-.078, mz + .03), (.078, mz + .03), (.07, mz + .008), (-.07, mz + .008)], white, y - .005, g)
    else:
        f = {"line": lambda t: 0, "smile": lambda t: .032 * t * t, "frown": lambda t: -.032 * t * t,
             "smirk": lambda t: .03 * max(0, t) ** 1.5, "wobble": lambda t: .013 * math.sin(t * 8)}[mouth]
        flat(stroke([(.082 * t, mz + f(t)) for t in [i / 24 - 1 for i in range(49)]], .012), ink, y - .004, g)
    if name == "cry":
        for s in (-1, 1):
            flat(oval(s * .145, .155, .017, .055), mat("#9ADBFF", .1, .5), y - .009, g)
    if name in ("scared", "shock"):
        flat(oval(.235, .40, .014, .026), mat("#9ADBFF", .1, .5), y - .009, g)
    if name in ("happy", "smile", "sneeze"):
        for s in (-1, 1):
            flat(oval(s * .215, .19, .035, .02), mat("#F08A7E", .9), y - .001, g)
    return g


# ---------- characters ----------
class Actor:
    def __init__(self, name, cfg):
        with open(os.path.join(ROOT, "library/characters/cast.json")) as f:
            spec = json.load(f)[name.split("#")[0]]
        self.cfg, self.spec, self.size = cfg, spec, spec.get("size", 1)
        self.seed = sum(map(ord, name))
        self.root = empty()
        self.root.scale = [self.size] * 3
        shirt, pants, skin, hair = mat(spec["shirt"]), mat(spec["pants"]), mat(spec["skin"]), mat(spec["hair"], .55)
        self.hips = empty((0, 0, .62), self.root)
        self.legs, self.arms = [], []
        for s in (-1, 1):
            p = empty((s * .165, 0, .62), self.root)
            box((.30, .31, .60), pants, parent=p, move=(0, 0, -.29), bevel=.04)
            box((.32, .38, .14), mat(spec["shoes"]), parent=p, move=(0, -.03, -.55), bevel=.05)
            self.legs.append(p)
            a = empty((s * .445, 0, .60), self.hips)
            box((.23, .26, .46), shirt, parent=a, move=(0, 0, -.19), bevel=.05)
            box((.21, .23, .17), skin, parent=a, move=(0, 0, -.49), bevel=.06)
            box((.245, .275, .06), shirt, parent=a, move=(0, 0, -.40), bevel=.02)
            self.arms.append(a)
        box((.66, .36, .68), shirt, parent=self.hips, move=(0, 0, .34), bevel=.06)
        if spec.get("coat"):
            box((.70, .40, .50), shirt, parent=self.hips, move=(0, .015, -.12), bevel=.05)
            box((.26, .02, .56), mat(spec["vest"]), parent=self.hips, move=(0, -.19, .36), bevel=.008)
            for z in (.18, .32, .46):
                ball(.024, mat("#E8B93A", .25, 0, 1), (0, -.205, z), self.hips)
            for s in (-1, 1):
                box((.09, .03, .5), mat("#3C2C50"), (s * .15, -.195, .4), (0, s * .18, 0), self.hips, .01)
        if spec.get("apron"):
            box((.46, .02, .62), mat(spec["apron"]), parent=self.hips, move=(0, -.19, .2), bevel=.008)
        if spec.get("hood"):
            ring(.2, .075, shirt, (0, .05, .69), self.hips, (1.15, 1, .8), (-.25, 0, 0))
            box((.38, .03, .17), mat(spec.get("trim", spec["shirt"])), parent=self.hips, move=(0, -.185, .16), bevel=.02)
            for s in (-1, 1):
                box((.02, .02, .17), mat("#F2EFE6"), (s * .07, -.195, .5), (0, 0, 0), self.hips, .008)
        self.tail = None
        if cfg.get("scarf", spec.get("scarf")):
            sm = mat("#D42A2A", .9)
            ring(.215, .075, sm, (0, 0, .70), self.hips, (1.18, 1.0, .95))
            ring(.205, .06, mat("#B81F22", .9), (0, -.01, .635), self.hips, (1.18, 1.02, .8), (.1, .06, 0))
            self.tail = empty((.13, -.21, .64), self.hips)
            box((.15, .05, .46), sm, parent=self.tail, move=(0, 0, -.22), bevel=.02)
            for z in (-.33, -.39):
                box((.155, .055, .025), mat("#F6E7D0", .9), parent=self.tail, move=(0, 0, z), bevel=.005)
        self.head = empty((0, 0, .70), self.hips)
        box((.62, .56, .56), skin, parent=self.head, move=(0, 0, .28), bevel=.11)
        for s in (-1, 1):
            box((.05, .12, .13), skin, parent=self.head, move=(s * .32, .01, .27), bevel=.03)
        self.hair(spec["style"], hair, spec)
        if spec.get("moustache"):
            for s in (-1, 1):
                cone(.055, .015, .24, mat("#F1EDE6", .8), (s * .10, -.30, .165), (0, s * 1.8, 0), self.head, scale=(1, .6, 1))
        self.faces = [(0, face(self.head, spec, cfg.get("face", "calm"), -.281))]
        if "then" in cfg:
            self.faces.append((cfg["then"][1], face(self.head, spec, cfg["then"][0], -.281)))

    def hair(self, style, m, spec):
        h, r = self.head, random.Random(self.seed)
        if style != "tophat":
            box((.68, .60, .20), m, parent=h, move=(0, .03, .53), bevel=.09)
        box((.68, .20, .48), m, parent=h, move=(0, .25, .36), bevel=.08)
        for s in (-1, 1):
            box((.06, .26, .26), m, parent=h, move=(s * .325, .1, .43), bevel=.025)
        if style in ("messy", "pigtails", "bun"):
            for i, x in enumerate((-.25, -.13, 0, .13, .25)):
                cone(.095, .0, .17 + .05 * r.random(), m, (x, -.285, .50), (math.pi - .12, .25 * (i - 2) / 2 + .15, 0), h, 5, scale=(1, .55, 1), smooth=False)
        if style == "messy":
            for row, (y, z, n) in enumerate(((-.17, .60, 4), (.02, .64, 5), (.20, .60, 4))):
                for i in range(n):
                    x = (i - (n - 1) / 2) * .155
                    cone(.15, 0, .34 + .06 * r.random(), m, (x, y, z), (.55 - .5 * row + r.uniform(-.1, .1), x * 2.4 + .25, 0), h, 6, smooth=False)
            for s in (-1, 1):
                for z in (.42, .28):
                    cone(.10, 0, .24, m, (s * .35, .08, z), (0, s * 2.5, 0), h, 5, scale=(.6, 1, 1), smooth=False)
        if style == "short":
            box((.60, .10, .10), m, parent=h, move=(0, -.25, .55), bevel=.04)
        if style == "bun":
            ball(.17, m, (0, .16, .72), h)
        if style == "pigtails":
            for s in (-1, 1):
                ring(.05, .025, mat(spec["ties"]), (s * .37, .1, .42), h, rot=(0, 1.2, 0))
                ball(.12, m, (s * .46, .1, .30), h, (1, 1, 1.45), (0, -s * .3, 0))
        if style == "tophat":
            hat = mat("#17121E", .5)
            cone(.50, .50, .045, hat, (0, 0, .555), parent=h, n=40)
            cone(.31, .35, .50, hat, (0, 0, .82), parent=h, n=40)
            cone(.325, .328, .09, mat(spec["vest"]), (0, 0, .63), parent=h, n=40)

    def place(self, u):
        a = Vector(self.cfg.get("at", [0, 0]))
        b = Vector(self.cfg.get("to", a))
        return a.lerp(b, u)

    def pose(self, t, u):
        """t = seconds into the shot, u = 0..1 through the shot."""
        c, act = self.cfg, self.cfg.get("act", "idle")
        pos, yaw = self.place(u), math.radians(c.get("turn", 0))
        if "to" in c and c["to"] != c.get("at"):
            d = Vector(c["to"]) - Vector(c.get("at", [0, 0]))
            yaw = math.atan2(d.x, -d.y)
        arms, legs, spread = [0, 0], [0, 0], .06
        lean = tilt = headx = headz = bob = 0
        ph = self.seed
        if act in ("idle", "talk"):
            b = math.sin(t * 2.6 + ph)
            bob, arms, spread = .008 * b, [.05 * b, -.05 * b], .07 + .015 * b
            headz, tilt = .05 * math.sin(t * 1.3 + ph), .03 * math.sin(t * 1.7 + ph)
            if act == "talk":
                arms[1] = .9 + .25 * math.sin(t * 9)
        elif act == "freeze":
            r = random.Random(self.seed)
            arms, legs = [r.uniform(-.5, .8), r.uniform(-.8, .5)], [r.uniform(-.25, .25), 0]
            headz, spread = r.uniform(-.25, .25), .1
        elif act == "tremble":
            headz = .012 * math.sin(t * 60)
            arms, spread, headx = [.15, .15], .04, .02 * math.sin(t * 47)
        elif act in ("walk", "run"):
            run = act == "run"
            w = t * (13 if run else 6.5) + ph
            s = math.sin(w)
            legs = [s * (.95 if run else .5), -s * (.95 if run else .5)]
            arms = [-s * (1.1 if run else .42), s * (1.1 if run else .42)]
            bob, lean, spread = abs(math.cos(w)) * (.1 if run else .03), .28 if run else .03, .12
            headz = .05 * s
        elif act == "hold":
            arms, spread = [1.25 + .02 * math.sin(t * 2.5), 1.25 + .02 * math.sin(t * 2.5)], -.22
            headx, tilt = .22, .04 * math.sin(t * 1.5)
        elif act == "point":
            arms = [0, 1.5]
        elif act == "sneeze":
            k = min(1, t / .28)
            headx, lean = (-.35 * k, -.12 * k) if t < .32 else (.5 * math.exp(-(t - .32) * 3), .3 * math.exp(-(t - .32) * 3))
            arms = [.6, .6] if t < .32 else [1.4, 1.4]
        elif act == "reach":
            arms, spread, lean = [1.35 + .1 * math.sin(t * 4), 1.35 - .1 * math.sin(t * 4)], .05, .1
        elif act == "wave":
            arms, tilt = [0, 2.7], .08
            spread = -.38 + .2 * math.sin(t * 10)
        elif act == "tense":
            headx, lean = .12, .08
            arms, spread = [-.3, -.3], .18
        elif act == "hug":
            arms, spread, lean = [1.45, 1.45], -.35, .1
        else:
            sys.exit("Unknown act: " + act)
        self.root.location = (pos.x, pos.y, bob)
        self.root.rotation_euler = (0, 0, yaw)
        self.hips.rotation_euler = (lean, 0, 0)
        self.head.rotation_euler = (headx - lean * .6, tilt, headz + math.radians(c.get("look", 0)))
        for i, s in enumerate((-1, 1)):
            self.arms[i].rotation_euler = (-arms[i], -s * spread, 0)
            self.legs[i].rotation_euler = (-legs[i], 0, 0)
        if self.tail:
            wind = .5 if act == "run" else .06
            self.tail.rotation_euler = (-wind + .1 * math.sin(t * 7), .12 * math.sin(t * 5), 0)
        v = c.get("vanish")
        gone = v is not None and u >= v
        app = c.get("appear")
        self.show(not gone and (app is None or u >= app), u)

    def show(self, on, u):
        live = max((f for f in self.faces if u >= f[0]), key=lambda f: f[0])
        for o in self.root.children_recursive:
            o.hide_render = not on
        if on:
            for f in self.faces:
                for o in f[1].children:
                    o.hide_render = f is not live

    def moving(self):
        return [self.root, self.hips, self.head, *self.arms, *self.legs] + ([self.tail] if self.tail else [])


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


def house(loc, yaw, r, night, wall, roof):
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
            box((.07, d + .92, .24), mat(roof, .9), (s * (w / 4 + .12) + f * sl * math.cos(ang), 0, h + rh / 2 - .02 - s * f * sl * math.sin(ang)), (0, s * ang, 0), p, .02)
        box((.2, .2, h), wood, (s * w / 2, -d / 2, h / 2), (0, 0, 0), p, .02)
    f = -d / 2
    for z in (.15, h * .5, h - .1):
        box((w + .1, .16, .18), wood, (0, f, z), (0, 0, 0), p, .02)
    lit = mat("#FFB347", .4, 5) if night else mat("#8FC3DC", .15)
    box((1.05, .14, 2.0), mat("#7A4527", .7), (-w * .22, f - .03, 1.05), (0, 0, 0), p, .03)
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
    cone(1.05, 1.05, .15, trim, (0, -1.75, 6.7), (math.pi / 2, 0, 0), p, 40)
    cone(.92, .92, .18, mat("#FFF3D0", .5, 2.0 if night else .1), (0, -1.77, 6.7), (math.pi / 2, 0, 0), p, 40)
    for a, l in ((0, .7), (-1.05, .5)):
        box((.08, .05, l), mat("#1A1012"), (0, -1.9, 6.7), (0, a, 0), p, .01, (0, 0, l / 2))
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


def town(light):
    night, r = light in ("night", "snow", "dusk"), random.Random(4)
    disc = cone(16, 16, .2, cobble(), (0, 0, -.1), n=64)
    cone(120, 120, .2, mat("#6FA544" if light != "snow" else "#DDE8F2", .95), (0, 0, -.16), n=48)
    walls = ["#F1DDB8", "#E9C6A0", "#D9E0D2", "#F0D2C0", "#E6DCC6"]
    roofs = ["#B5483A", "#3F6E8C", "#8A5A9E", "#C77B30", "#4C7D5A"]
    homes = []
    for i in range(14):
        a = math.radians(90 + 25.7 * i)
        if i == 0:
            continue
        homes.append(house((13.6 * math.cos(a), 13.6 * math.sin(a), 0), a - math.pi / 2, r, night, walls[i % 5], roofs[(i * 2) % 5]))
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
        a = math.radians(64 + 60 * i)
        homes.append(tree((10.2 * math.cos(a), 10.2 * math.sin(a), 0), r, .9 + .3 * r.random(), "#5FA83C" if light != "snow" else "#E4EEF6"))
        b = math.radians(12 + 60 * i)
        q = empty((9.6 * math.cos(b), 9.6 * math.sin(b), 0))
        for k in range(2 + i % 2):
            box((.8, .8, .8), mat("#A9713F", .85), (.95 * (k % 2), .2 * k, .4 + .8 * (k // 2)), (0, 0, .3 * k), q, .04)
        homes.append(q)
    return {"homes": homes, "bell": bell, "ground": disc}


def field(light):
    r = random.Random(8)
    cone(200, 200, .2, mat("#8FBF4A", .95), (0, 0, -.1), n=48)
    for i in range(7):
        ball(14, mat("#7FB04A", .95), (-60 + 20 * i, 62 + 6 * (i % 2), -7), scale=(1.6, 1, .8), n=32)
    me = bpy.data.meshes.new("grass")
    v, f = [], []
    for i in range(9000):
        a, q = r.uniform(0, math.tau), 1.1 + 26 * r.random() ** 1.4
        x, y, h, b = q * math.cos(a), q * math.sin(a), r.uniform(.1, .3), r.uniform(0, 3)
        dx, dy = .025 * math.cos(b), .025 * math.sin(b)
        n = len(v)
        v += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + r.uniform(-.08, .08), y + r.uniform(-.08, .08), h)]
        f.append((n, n + 1, n + 2))
    me.from_pydata(v, [], f)
    add("grass", me, mat("#A8D05A", .9), smooth=False)
    for i in range(160):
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
    def __init__(self, focus, lens, color, speed, count, size, glow):
        r, v, f = random.Random(5), [], []
        for i in range(count):
            p = Vector((r.uniform(-7, 7), r.uniform(-7, 7), r.uniform(-1, 11)))
            if math.hypot(p.x + focus[0] - lens.x, p.y + focus[1] - lens.y) < 1.5:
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


class Camera:
    def __init__(self, cfg, actors):
        self.c, self.actors = cfg, actors
        self.h, self.z, lens = SIZES[cfg.get("size", "medium")]
        self.who = actors.get(cfg["on"]) if isinstance(cfg.get("on"), str) else None
        if self.who:
            self.h, self.z = self.h * self.who.size ** .8, self.z * self.who.size
        self.aim = None
        if self.who and cfg.get("size") in ("close", "extreme") and "z" not in cfg:
            self.who.pose(.1, 0)
            bpy.context.view_layer.update()
            eye = self.who.head.matrix_world @ Vector((0, -.28, .285 if cfg["size"] == "extreme" else .20))
            self.aim = eye - self.who.root.matrix_world.translation
        self.z = cfg.get("z", self.z)
        self.h = cfg.get("height", self.h)
        d = bpy.data.cameras.new("cam")
        d.sensor_fit, d.sensor_height, d.lens = "VERTICAL", 36, lens
        d.shift_y, d.clip_end, d.clip_start = -cfg.get("lift", .07), 400, .03
        self.vf = 2 * math.atan(18 / lens)
        self.o = bpy.data.objects.new("cam", d)
        bpy.context.collection.objects.link(self.o)
        bpy.context.scene.camera = self.o
        self.dist = self.h / 2 / math.tan(self.vf / 2)
        if cfg.get("size") in ("medium", "close", "extreme"):
            d.dof.use_dof, d.dof.aperture_fstop = True, .9 if cfg.get("size") == "medium" else .7
        self.az = cfg.get("angle", 0)

    def focus(self, u):
        if self.who:
            p = self.who.place(u if self.c.get("follow", True) else 0)
            if self.aim:
                return Vector((p[0], p[1], 0)) + self.aim
        else:
            p = self.c.get("on", [0, 0])
        return Vector((p[0], p[1], self.z))

    def pose(self, t, u):
        c, v, move = self.c, self.c.get("speed", 8) / 100, self.c.get("move", "push")
        f, az, d, side = self.focus(u), self.az, self.dist, 0
        t2 = t + .12 * (1 - math.exp(-t * 14))  # quick start, then settle
        if move == "push":
            d /= 1 + v * t2
        elif move == "pull":
            d *= 1 + v * t2
        elif move == "orbit":
            az += v * 100 * t2
            d /= 1 + .04 * t2
        elif move == "slide":
            side = v * self.h * (t2 - .4)
        elif move == "rise":
            f.z += v * self.h * t2
        elif move != "still":
            sys.exit("Unknown camera move: " + move)
        a, e = math.radians(az), math.radians(c.get("tilt", 4))
        way = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        right = Vector((math.cos(a), math.sin(a), 0))
        s = c.get("shake", .15) * .02 * self.h
        wob = right * s * math.sin(t * 5.1) + Vector((0, 0, 1)) * s * math.sin(t * 6.7 + 1)
        self.o.location = f + way * d + right * side + wob
        self.o.location.z = max(.12, self.o.location.z)
        look = self.o.location - (f + right * side)
        self.o.rotation_euler = look.to_track_quat("Z", "Y").to_euler()
        self.o.data.dof.focus_distance = max(.1, look.length - (0 if self.aim else .28))

    def moving(self):
        return [self.o]


class LightRig:
    def __init__(self, parts, cam):
        self.parts, self.cam = parts, cam

    def pose(self, t, u):
        for o, v in self.parts:
            o.location = self.cam.focus(u) + v

    def moving(self):
        return [o for o, _ in self.parts]


def save(s, actors):
    """Keep the finished scene as a .blend that opens looking through the shot's camera."""
    sc = bpy.context.scene
    sc.name = "shot {}".format(s["id"])
    sc.frame_start, sc.frame_end = 0, s["frames"] - 1
    sc.frame_set(0)
    for name, a in actors.items():
        a.root.name, a.hips.name, a.head.name = name, name + " body", name + " head"
        for side, arm, leg in zip(("right", "left"), a.arms, a.legs):
            arm.name, leg.name = "{} {} arm".format(name, side), "{} {} leg".format(name, side)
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


# ---------- one shot ----------
def shoot(s, job):
    global MATS
    MATS = {}
    bpy.ops.wm.read_factory_settings(use_empty=not s.get("save"))
    for o in list(bpy.data.objects):  # the normal start-up scene, needed for saving, comes with a cube
        bpy.data.objects.remove(o)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc = bpy.context.scene
    light, place = s.get("light", "day"), s.get("place", "town")
    world = {"town": town, "field": field}[place](light)
    actors = {k: Actor(k, v) for k, v in s.get("cast", {}).items()}
    frames, dur = s["frames"], s["frames"] / FPS
    cam = Camera(s.get("cam", {}), actors)
    f0 = cam.focus(0)
    follow = LightRig(lights(light, cam.az, f0, min(2.2, max(.8, cam.h / 2.2))), cam)
    things = [*actors.values(), cam, follow]
    cam.pose(0, 0)
    lens = cam.o.location.copy()
    for a in actors.values():
        if a.cfg.get("vanish") is not None:
            things.append(Burst(a.place(a.cfg["vanish"]), a.size, a.cfg["vanish"] * dur))
    fx = s.get("fx", [])
    if "snow" in fx:
        things.append(Drift(f0, lens, "#FFFFFF", 1.3, 1500, .017, .8))
    if "motes" in fx:
        things.append(Drift(f0, lens, "#FFE9A8", -.25, 320, .011, 6))
    homes = world["homes"]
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
    picks = s.get("picks") or range(frames)
    for i in picks:
        t, u = i / FPS, i / max(1, frames - 1)
        for x in things:
            x.pose(t, u)
            for o in x.moving():
                for path in ("location", "rotation_euler", "scale"):
                    o.keyframe_insert(path, frame=i)
        for a in actors.values():
            if a.cfg.get("vanish") is not None or a.cfg.get("appear") is not None or len(a.faces) > 1:
                for o in a.root.children_recursive:
                    o.keyframe_insert("hide_render", frame=i)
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
    for shot in JOB["shots"]:
        shoot(shot, JOB)
