"""Blender side: rooms, props and effects a plan can place in a shot with "props": [{"kind": ..., "at": [x, y], ...}].

A prop is a function (settings) listed in PROPS. It returns None (it just stands there) or something with pose(t, u) and moving();
key(i) as well if it animates more than position, turn and size. Moments ("new", "wash", "when", "appear", "vanish") are 0-1 in the shot.
The small models at the top (box of keepsakes, shoe, bucket...) are also worn or held by people: see wardrobe.py.
"""
import math
import random

import bpy
from mathutils import Vector

from shapes import add, ball, box, cone, empty, mat, rgb, ring

YELLOW, SLOTS = "#FFC21A", 22  # colour of a stripe; boards on a house wall, so the most stripes it can show


def smooth(k):
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


# ---------- small models, in metres, standing on z=0 ----------
def shoe(parent, loc=(0, 0, 0), size=.3, color="#F2EFE6", trim="#1F8A8C", rot=(0, 0, 0), name=None):
    """A trainer pointing to -Y, `size` long. `name`: written on its side."""
    p = empty(loc, parent)
    p.rotation_euler, p.scale = rot, [size] * 3
    box((.44, 1.0, .11), mat("#FFFFFF", .7), (0, 0, .055), parent=p, bevel=.05)
    box((.4, .92, .2), mat(color, .6), (0, 0, .19), parent=p, bevel=.09)
    box((.38, .48, .3), mat(color, .6), (0, .2, .36), parent=p, bevel=.1)
    box((.26, .34, .06), mat("#3A3036", .9), (0, .22, .5), parent=p, bevel=.03)
    box((.42, .24, .14), mat(trim, .6), (0, -.39, .17), parent=p, bevel=.06)
    box((.42, .12, .3), mat(trim, .6), (0, .42, .28), parent=p, bevel=.05)
    for i in range(3):
        box((.24, .05, .04), mat("#FFFFFF", .8), (0, -.2 + .1 * i, .3 + .035 * i), (.3, 0, 0), p, .015)
    if name:
        box((.03, .44, .2), mat("#FFF6DC", .9), (.2, .16, .34), parent=p, bevel=.012)
        words(name, .17, "#2B2028", (.222, .16, .34), (math.pi / 2, 0, math.pi / 2), p)
    return p


def words(text, size, color, loc, rot, parent=None):
    c = bpy.data.curves.new("words", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude = text, size, "CENTER", "CENTER", .006
    c.materials.append(mat(color, .8))
    o = bpy.data.objects.new("words", c)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    return o


def ribbon(parent, loc, size, color="#B25BE0", rot=(0, 0, 0)):
    p = empty(loc, parent)
    p.rotation_euler, p.scale = rot, [size] * 3
    m = mat(color, .6)
    for s in (-1, 1):
        cone(.3, .07, .5, m, (s * .27, 0, 0), (0, -s * math.pi / 2, 0), p, 10, scale=(1, .45, 1))
        box((.17, .05, .6), m, (s * .16, 0, -.32), (0, -s * .35, 0), p, .02)
    ball(.13, m, (0, -.03, 0), p, n=12)
    return p


def glove(parent, loc, size, rot=(0, 0, 0)):
    """A thick work glove, scorched at the fingers."""
    p = empty(loc, parent)
    p.rotation_euler, p.scale = rot, [size] * 3
    tan, burnt = mat("#B5763F", .9), mat("#2A211F", .95)
    box((.5, .2, .5), tan, (0, 0, 0), parent=p, bevel=.08)
    box((.56, .26, .2), mat("#7A4527", .9), (0, 0, -.32), parent=p, bevel=.05)
    for i in range(4):
        box((.115, .17, .34 - .05 * abs(i - 1.5)), burnt, (-.19 + .127 * i, 0, .36), parent=p, bevel=.05)
    box((.16, .18, .34), tan, (.26, 0, -.02), (0, .6, 0), p, .05)  # thumb, burnt at the tip
    box((.15, .17, .17), burnt, (.36, 0, .14), (0, .6, 0), p, .05)
    return p


def keepbox(parent=None, loc=(0, 0, 0), size=1.0, filled=True, lid=None, rot=(0, 0, 0), only=None):
    """The wooden box: .62 wide, .44 deep, .3 high. `lid`: "on", "off" (leaning behind) or None. `only`: "shoe" leaves one thing in it."""
    p = empty(loc, parent)
    p.rotation_euler, p.scale = rot, [size] * 3
    wood, dark, iron = mat("#9A6238", .8), mat("#5E3820", .9), mat("#D9A23A", .35, .1, .3)
    box((.62, .44, .04), dark, (0, 0, .02), parent=p, bevel=.01)
    for s in (-1, 1):
        box((.62, .04, .3), wood, (0, s * .2, .15), parent=p, bevel=.012)
        box((.04, .44, .3), wood, (s * .29, 0, .15), parent=p, bevel=.012)
        for t in (-1, 1):
            box((.07, .07, .31), iron, (s * .29, t * .2, .155), parent=p, bevel=.012)
    if lid == "on":
        box((.66, .48, .06), wood, (0, 0, .33), parent=p, bevel=.02)
        box((.1, .02, .12), iron, (0, -.245, .29), parent=p, bevel=.01)
        return p
    if lid == "off":
        box((.66, .06, .48), wood, (0, .29, .23), (.22, 0, 0), p, .02)
    if only == "shoe":
        shoe(p, (0, 0, .2), .3, "#CFE8F5", "#5B9BD5", (.1, 0, .7))
        return p
    if filled:
        r = random.Random(7)
        colors = ["#D8453E", "#3F7CAC", "#6FA544", "#E8B93A", "#8A5A9E", "#E88A4A", "#EDE6D8", "#4A7C74"]
        for i in range(17):  # the other people's things
            c, x, y, z = mat(colors[i % 8], .75), r.uniform(-.22, .22), r.uniform(-.13, .13), r.uniform(.05, .15)
            a = (r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 6))
            [lambda: box((.12, .09, .035), c, (x, y, z), a, p, .01), lambda: ring(.05, .014, c, (x, y, z), p, rot=a),
             lambda: ball(.042, c, (x, y, z), p, n=12), lambda: cone(.045, .03, .07, c, (x, y, z), a, p, 10)][i % 4]()
        ribbon(p, (-.17, -.05, .25), .2, rot=(-1.0, .1, .3))
        glove(p, (.02, .06, .24), .25, (-1.1, 0, -.25))
        shoe(p, (.18, -.04, .2), .17, "#CFE8F5", "#5B9BD5", (.12, 0, .55))
    return p


def pail(parent, loc=(0, 0, 0), size=1.0, full=True):
    p = empty(loc, parent)
    p.scale = [size] * 3
    tin = mat("#8E9BAA", .35, 0, .5)
    cone(.15, .2, .34, tin, (0, 0, .17), parent=p, n=20)
    ring(.2, .016, mat("#5C6672", .4), (0, 0, .34), p)
    ring(.2, .012, mat("#5C6672", .4), (0, 0, .36), p, (1, 1, 1), (math.pi / 2, 0, 0))
    if full:
        cone(.185, .185, .02, mat("#4FB4EA", .1, .3), (0, 0, .335), parent=p, n=20)
    return p


# ---------- houses ----------
def boards(w, h, stripes=0, base="#EFE4CC", cover=None):
    """Painted boards. The lowest `stripes` boards are yellow. Value "new" 0-1 paints one more from left to right;
    `cover` hides everything under that color until value "wash" runs it off from the top, 0-1.
    Coordinates are the object's own, so the wall must stand on z=0 of its mesh."""
    m = bpy.data.materials.new("boards")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]

    def calc(op, a, c=0.0, d=None):
        x = n.new("ShaderNodeMath")
        x.operation = op
        for k, v in enumerate((a, c) if d is None else (a, c, d)):
            if isinstance(v, (int, float)):
                x.inputs[k].default_value = v
            else:
                l.new(v, x.inputs[k])
        return x.outputs[0]

    def blend(f, a, c):
        x = n.new("ShaderNodeMix")
        x.data_type = "RGBA"
        l.new(f, x.inputs[0])
        for k, v in ((6, a), (7, c)):
            if isinstance(v, str):
                x.inputs[k].default_value = rgb(v)
            else:
                l.new(v, x.inputs[k])
        return x.outputs[2]

    def value(name, start):
        x = n.new("ShaderNodeValue")
        x.name = name
        x.outputs[0].default_value = start
        return x.outputs[0]

    co, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    l.new(co.outputs["Object"], sep.inputs[0])
    row = calc("DIVIDE", sep.outputs["Z"], h / SLOTS)
    index = calc("FLOOR", row)
    painted = calc("LESS_THAN", index, stripes - .5)
    fresh = calc("MULTIPLY", calc("COMPARE", index, float(stripes), .1), calc("LESS_THAN", calc("ADD", calc("DIVIDE", sep.outputs["X"], w), .5), value("new", 0)))
    part = calc("FRACT", row)
    band = calc("MULTIPLY", calc("GREATER_THAN", part, .1), calc("LESS_THAN", part, .86))  # a rim of the old color keeps the stripes countable
    color = blend(calc("MULTIPLY", calc("MAXIMUM", painted, fresh), band), base, YELLOW)
    if cover:
        noise, scale = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = (5.5, 5.5, .35)  # stretched downwards: runs, not blots
        l.new(co.outputs["Object"], scale.inputs[0])
        l.new(scale.outputs[0], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 1
        high = calc("SUBTRACT", 1, calc("DIVIDE", sep.outputs["Z"], h * 1.05))
        line = calc("ADD", calc("MULTIPLY", high, .6), calc("MULTIPLY", noise.outputs["Fac"], .5))
        color = blend(calc("GREATER_THAN", line, value("wash", 0)), color, cover)
    groove = calc("LESS_THAN", part, .06)
    dark = n.new("ShaderNodeMix")
    dark.data_type, dark.blend_type = "RGBA", "MULTIPLY"
    l.new(groove, dark.inputs[0])
    l.new(color, dark.inputs[6])
    dark.inputs[7].default_value = (.62, .58, .56, 1)
    l.new(dark.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .75
    return m


class Painted:
    """Moves the "new" and "wash" values of a painted wall."""
    def __init__(self, m, new, wash, dur, secs):
        self.m, self.new, self.wash, self.dur, self.secs = m, new, wash, dur, secs

    def pose(self, t, u):
        v = self.m.node_tree.nodes
        if self.new is not None:
            v["new"].outputs[0].default_value = smooth((t - self.new * self.dur) / .7)
        if self.wash is not None and "wash" in v:
            v["wash"].outputs[0].default_value = 1.12 * (min(1, max(0, (t - self.wash * self.dur) / self.secs)) ** .8)

    def moving(self):
        return []

    def key(self, i):
        for name in ("new", "wash"):
            if name in self.m.node_tree.nodes:
                self.m.node_tree.nodes[name].outputs[0].keyframe_insert("default_value", frame=i)


def boardhouse(p, c):
    """`stripes` 0-21, `new` when one more is painted, `cover` a color hiding them, `wash` when it runs off, `washed` 0-1 already gone,
    `base`, `roof`, `door` colors, `sign`: "bread" for the bakery. Front wall 2.1 m before `at`."""
    w, d, h, rh = c.get("wide", 5.0), 4.2, 4.4, 2.3
    f, night = -d / 2, c["night"]
    m = boards(w, h, c.get("stripes", 0), c.get("base", "#EFE4CC"), c.get("cover"))
    if c.get("washed"):
        m.node_tree.nodes["wash"].outputs[0].default_value = 1.12 * c["washed"]
    box((w, d, h), m, parent=p, move=(0, 0, h / 2), bevel=0)
    x, y = w / 2, d / 2
    me = bpy.data.meshes.new("gable")
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (0, -y, rh), (-x, y, 0), (x, y, 0), (0, y, rh)], [], [(0, 1, 2), (5, 4, 3)])
    add("gable", me, mat(c.get("cover") or c.get("base", "#EFE4CC"), .85), (0, 0, h), parent=p, smooth=False)
    trim, roof = mat(c.get("trim", "#6B4632"), .8), c.get("roof", "#7A4A3A")
    slope, ang = math.hypot(x + .35, rh + .2), math.atan2(rh, x)
    for s in (-1, 1):
        box((slope + .25, d + .9, .2), mat(roof, .75), (s * (w / 4 + .12), 0, h + rh / 2 - .02), (0, s * ang, 0), p, .05)
        for k in range(1, 5):
            q = k / 5 - .5
            box((.07, d + .92, .24), mat(roof, .9), (s * (w / 4 + .12) + q * slope * math.cos(ang), 0, h + rh / 2 - .02 - s * q * slope * math.sin(ang)), (0, s * ang, 0), p, .02)
        box((.16, .16, h), trim, (s * x, f, h / 2), parent=p, bevel=.02)
    box((w + .1, .14, .14), trim, (0, f, h), parent=p, bevel=.02)
    lit = mat("#FFB347", .4, 5) if night else mat("#8FC3DC", .15)
    dx = -w * .24
    box((1.3, .1, 2.25), trim, (dx, f, 1.12), parent=p, bevel=.03)
    box((1.05, .14, 2.05), mat(c.get("door", "#7A4527"), .7), (dx, f - .03, 1.05), parent=p, bevel=.03)
    ball(.06, mat("#E8B93A", .3, 0, 1), (dx + .36, f - .13, 1.05), p)
    box((1.5, .5, .14), mat("#A79A8E", .9), (dx, f - .25, .07), parent=p, bevel=.03)
    for wx, wz in ((w * .25, 1.55), (-w * .02, h + .85)):
        box((1.0, .1, 1.05), trim, (wx, f - .02, wz), parent=p, bevel=.02)
        box((.82, .1, .87), lit, (wx, f - .05, wz), parent=p, bevel=0)
        box((.06, .1, .9), trim, (wx, f - .08, wz), parent=p, bevel=.01)
        box((.84, .1, .06), trim, (wx, f - .08, wz), parent=p, bevel=.01)
    if c.get("sign") == "bread":
        for i in range(7):
            box((w * .86 / 7, .95, .07), mat("#FFF3E0" if i % 2 else "#D8653E", .85), (-w * .43 + w * .86 / 7 * (i + .5), f - .45, 2.75), (.38, 0, 0), p, .01)
        box((1.5, .14, .8), mat("#6B4632", .8), (0, f - .1, 3.6), parent=p, bevel=.05)
        for s in (-1, 0, 1):
            ball(.2, mat("#E0A050", .8), (s * .3, f - .2, 3.62), p, scale=(1, .5, .9), n=14)
        box((.95, .14, .24), mat("#D08A3C", .8), (0, f - .2, 3.5), parent=p, bevel=.08)
    if c.get("new") is not None or c.get("wash") is not None:
        return Painted(m, c.get("new"), c.get("wash"), c["dur"], c.get("secs", 1.8))


# ---------- fire, smoke, water ----------
def tongue(m):
    """One low-poly flame, 1 high."""
    n, v, f = 6, [], []
    rings = [(.0, .16), (.16, .33), (.38, .34), (.68, .17)]
    for z, r in rings:
        for i in range(n):
            a = i * math.tau / n
            v.append((r * math.cos(a), r * math.sin(a), z))
    v.append((.05, 0, 1))
    for j in range(len(rings) - 1):
        f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    k = (len(rings) - 1) * n
    f += [(k + i, k + (i + 1) % n, len(v) - 1) for i in range(n)]
    me = bpy.data.meshes.new("flame")
    me.from_pydata(v, [], f)
    o = add("flame", me, m, smooth=False)
    o.visible_shadow = False
    return o


def light(loc, power, color, radius=.3):
    d = bpy.data.lights.new("glow", "POINT")
    d.energy, d.color, d.shadow_soft_size, d.use_shadow = power, rgb(color)[:3], radius, False
    o = bpy.data.objects.new("glow", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


class Fire:
    """`wide` and `deep`: ground covered, `high`: flame height, `count`, `when` it starts (0 = already burning), `grow` seconds to full size."""
    def __init__(self, p, c):
        r = random.Random(c.get("seed", 3))
        w, d, h = c.get("wide", 1.2), c.get("deep", .4), c.get("high", 1.2)
        self.start, self.grow, self.bits = (c["when"] * c["dur"] if c.get("when") else None), c.get("grow", .8), []
        for i in range(c.get("count", 12)):
            layer = i % 3
            m = mat(["#FF4A0E", "#FF8A14", "#FFD23C"][layer], 1, [1.3, 1.7, 2.2][layer])
            o = tongue(m)
            o.parent = p
            size = h * [1, .72, .42][layer] * r.uniform(.75, 1.15)
            at = Vector((r.uniform(-.5, .5) * w, r.uniform(-.5, .5) * d - .06 * layer, 0))
            self.bits.append((o, at, size, r.uniform(1.1, 1.9), r.random(), r.uniform(0, 6), h * .45 if layer else 0))
        self.glow = light((0, -.5, h * .6), c.get("power", 260) * h, "#FF7A26")
        self.glow.parent = p

    def pose(self, t, u):
        k = 1 if self.start is None else smooth((t - self.start) / self.grow)
        for o, at, size, rate, ph, turn, rise in self.bits:
            q = (t * rate + ph) % 1
            live = math.sin(math.pi * min(1, q * 1.02)) ** .6 if rise else .82 + .18 * math.sin(t * 9 + turn)
            o.location = at + Vector((.05 * math.sin(t * 6 + turn), 0, rise * q))
            s = max(.0001, size * live * k)
            o.scale = (s * .8, s * .8, s * (1 + .16 * math.sin(t * 13 + turn)))
            o.rotation_euler = (0, .16 * math.sin(t * 7 + turn), turn + t)
        self.glow.location.x = .12 * math.sin(t * 17)
        self.glow.location.z = (self.bits[0][2] * .7 + .12 * math.sin(t * 23)) if k > .05 else -40  # unlit: far under the floor

    def moving(self):
        return [b[0] for b in self.bits] + [self.glow]


def puff(color):
    """Smoke: solid in the middle, fading out towards the rim."""
    m = bpy.data.materials.new("puff")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    n, l = m.node_tree.nodes, m.node_tree.links
    out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    rim, ramp, clear, join = (n.new("ShaderNode" + x) for x in ("LayerWeight", "ValToRGB", "BsdfTransparent", "MixShader"))
    n["Principled BSDF"].inputs["Base Color"].default_value = rgb(color)
    n["Principled BSDF"].inputs["Roughness"].default_value = 1
    rim.inputs[0].default_value = .5
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .12, .8
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.88, .88, .88, 1), (0, 0, 0, 1)
    l.new(rim.outputs["Facing"], ramp.inputs[0])
    l.new(ramp.outputs[0], join.inputs[0])
    l.new(clear.outputs[0], join.inputs[1])
    l.new(n["Principled BSDF"].outputs[0], join.inputs[2])
    l.new(join.outputs[0], out.inputs[0])
    return m


class Smoke:
    """Fat grey puffs climbing from `at`. `high`: how far they climb, `wide`, `size`, `count`."""
    def __init__(self, p, c):
        r, self.bits, self.high = random.Random(c.get("seed", 5)), [], c.get("high", 5)
        soft = [puff(x) for x in ("#3A3540", "#514A56", "#6A616C")]
        for i in range(c.get("count", 16)):
            o = ball(1, soft[i % 3], parent=p, n=16)
            o.visible_shadow = False
            self.bits.append((o, r.uniform(-.5, .5) * c.get("wide", 1.5), r.uniform(-.4, .4), r.random(), c.get("size", .7) * r.uniform(.7, 1.2), r.uniform(0, 6)))

    def pose(self, t, u):
        for o, x, y, ph, size, turn in self.bits:
            q = (t * .32 + ph) % 1
            o.location = (x + .9 * q * q + .15 * math.sin(t + turn), y, self.high * q)
            o.scale = [max(.0001, size * (.35 + .9 * q) * min(1, (1 - q) * 4, q * 8))] * 3
            o.rotation_euler = (turn, t * .5, turn)

    def moving(self):
        return [b[0] for b in self.bits]


class Splash:
    """Water thrown from `at` [x, y, z] to `to` [x, y, z] at moment `when`."""
    def __init__(self, p, c):
        r = random.Random(4)
        self.start, self.bits = c.get("when", 0) * c["dur"], []
        a, b = Vector((0, 0, 0)), Vector(c["to"]) - Vector(c["at3"])
        for i in range(c.get("count", 80)):
            o = ball(1, mat(["#4FB4EA", "#8AD4F7", "#D8F3FF"][i % 3], .08, .35), parent=p, n=10)
            fly = r.uniform(.42, .6)
            goal = b + Vector((r.gauss(0, .5), 0, r.gauss(0, .45)))
            self.bits.append((o, a, goal, fly, r.uniform(0, .16), r.uniform(.03, .12) * c.get("size", 1), r.uniform(-.8, .8)))

    def pose(self, t, u):
        for o, a, b, fly, late, size, side in self.bits:
            k = (t - self.start - late) / fly
            q = min(1, max(0, k))
            at = a.lerp(b, q) + Vector((0, 0, .45 * 4 * q * (1 - q)))
            way = (b - a) + Vector((0, 0, .45 * 4 * (1 - 2 * q))) if k < 1 else Vector((side, -.5, -9 * max(0, k - 1) * fly))
            over = max(0, k - 1) * fly
            at += Vector((side * over, -.5 * over, -4.5 * over * over))
            o.location = at
            s = max(.0001, size * (1 if 0 < k else 0) * max(0, 1 - over / .7))
            o.scale = s * .6, s * .6, s * 2.4  # drops stretch along the way they fly
            o.rotation_euler = way.to_track_quat("Z", "Y").to_euler()

    def moving(self):
        return [b[0] for b in self.bits]


class Haze:
    """Thick smoke in the air: soft sheets that always face the camera, one before and two behind the person in focus."""
    def __init__(self, cam, color="#8A6A58", thick=.5):
        self.cam, self.sheets = cam, []
        for k, off in enumerate((-.75, 1.1, 2.4)):
            m = bpy.data.materials.new("haze")
            m.use_nodes = True
            m.surface_render_method = "BLENDED"
            n, l = m.node_tree.nodes, m.node_tree.links
            out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
            glow, clear, join, noise, ramp, co = (n.new("ShaderNode" + x) for x in ("Emission", "BsdfTransparent", "MixShader", "TexNoise", "ValToRGB", "TexCoord"))
            glow.inputs[0].default_value = rgb(color)
            glow.inputs[1].default_value = .55
            noise.inputs["Scale"].default_value = .8
            l.new(co.outputs["Object"], noise.inputs["Vector"])
            l.new(noise.outputs["Fac"], ramp.inputs[0])
            ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .35, .72
            lo, hi = (.0, .42) if k == 0 else (.35, .85)
            ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = [lo * thick * 2] * 3 + [1], [min(1, hi * thick * 2)] * 3 + [1]
            l.new(ramp.outputs[0], join.inputs[0])
            l.new(clear.outputs[0], join.inputs[1])
            l.new(glow.outputs[0], join.inputs[2])
            l.new(join.outputs[0], out.inputs[0])
            me = bpy.data.meshes.new("haze")
            me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
            o = add("haze", me, m, smooth=False)
            o.visible_shadow = False
            self.sheets.append((o, off, k))

    def pose(self, t, u):
        c = self.cam.o
        m = c.rotation_euler.to_matrix()
        for o, off, k in self.sheets:
            d = max(.3, c.data.dof.focus_distance + off)
            o.location = c.location + m @ Vector((.35 * t * (1 if k % 2 else -1), .22 * t, -d))
            o.rotation_euler = c.rotation_euler

    def moving(self):
        return [s[0] for s in self.sheets]


# ---------- things lying around ----------
class Thrown:
    """A prop that flies: "fly": {"to": [x, y, z], "when": 0-1, "secs": .5, "high": .6, "spin": turns}."""
    def __init__(self, p, c):
        self.p, f = p, c["fly"]
        self.a, self.b, self.start = Vector(p.location), Vector(f["to"]), f.get("when", 0) * c["dur"]
        self.secs, self.high, self.spin, self.rot = f.get("secs", .5), f.get("high", .6), f.get("spin", 0), p.rotation_euler.copy()

    def pose(self, t, u):
        q = min(1, max(0, (t - self.start) / self.secs))
        self.p.location = self.a.lerp(self.b, q) + Vector((0, 0, self.high * 4 * q * (1 - q)))
        self.p.rotation_euler = (self.rot.x + self.spin * math.tau * q, self.rot.y, self.rot.z)

    def moving(self):
        return [self.p]


class Shown:
    """`appear` / `vanish` for a prop: it pops in, or is gone from that moment."""
    def __init__(self, p, c):
        self.p, self.a, self.v, self.dur, self.full = p, c.get("appear"), c.get("vanish"), c["dur"], p.scale[0]

    def pose(self, t, u):
        k = 1 if self.a is None else smooth((t - self.a * self.dur) / .16)
        if self.v is not None and u >= self.v:
            k = 0
        self.p.scale = [max(.0001, self.full * k)] * 3

    def moving(self):
        return [self.p]


def crate(p, c):
    keepbox(p, size=c.get("big", 1), filled=c.get("filled", True), lid=c.get("lid"), only=c.get("only"))


def trainer(p, c):
    shoe(p, size=c.get("big", .3), color=c.get("color", "#F2EFE6"), trim=c.get("trim", "#1F8A8C"), name=c.get("name"))


def babyshoe(p, c):
    shoe(p, size=c.get("big", .15), color="#CFE8F5", trim="#5B9BD5", name=c.get("name"))


def bow(p, c):
    ribbon(p, (0, 0, 0), c.get("big", .3), rot=c.get("lay", (0, 0, 0)))


def mitt(p, c):
    glove(p, (0, 0, 0), c.get("big", .3), c.get("lay", (0, 0, 0)))


def bucket(p, c):
    pail(p, size=c.get("big", 1), full=c.get("full", True))


def lawn(p, c):
    """Round patch of grass with tufts, so someone can lie on it in the paved square."""
    r, w = random.Random(9), c.get("wide", 6)
    cone(w, w, .04, mat("#6FA544", .95), (0, 0, .01), parent=p, n=40)
    v, f = [], []
    for i in range(int(420 * w)):
        a, q = r.uniform(0, math.tau), w * math.sqrt(r.random())
        x, y, h, b = q * math.cos(a), q * math.sin(a), r.uniform(.06, .17), r.uniform(0, 3)
        dx, dy, k = .02 * math.cos(b), .02 * math.sin(b), len(v)
        v += [(x - dx, y - dy, .03), (x + dx, y + dy, .03), (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), h)]
        f.append((k, k + 1, k + 2))
    me = bpy.data.meshes.new("tufts")
    me.from_pydata(v, [], f)
    add("tufts", me, mat("#9CCB55", .9), parent=p, smooth=False)


def paintpot(p, c):
    cone(.15, .15, .26, mat("#8E9BAA", .4, 0, .4), (0, 0, .13), parent=p, n=20)
    cone(.135, .135, .02, mat(c.get("color", "#FFFFFF"), .3), (0, 0, .26), parent=p, n=20)
    box((.09, .02, .13), mat(c.get("color", "#FFFFFF"), .4), (.07, -.15, .19), parent=p, bevel=.01)


PROPS = {"house": boardhouse, "fire": Fire, "smoke": Smoke, "splash": Splash, "box": crate, "shoe": trainer, "babyshoe": babyshoe, "ribbon": bow,
         "glove": mitt, "bucket": bucket, "lawn": lawn, "paint": paintpot}


def place(c, dur, night):
    """Build one prop; returns the list of things to animate."""
    if c["kind"] not in PROPS:
        raise SystemExit("Unknown prop: {}. Use: {}, sparks".format(c["kind"], ", ".join(PROPS)))
    at = list(c.get("at", [0, 0])) + [0]
    p = empty(at[:3])
    p.name = c["kind"]
    p.rotation_euler = [math.radians(x) for x in c["turn"]] if isinstance(c.get("turn"), list) else (0, 0, math.radians(c.get("turn", 0)))
    p.scale = [c.get("scale", 1)] * 3
    out = [PROPS[c["kind"]](p, {**c, "dur": dur, "night": night, "at3": at[:3]})]
    if c.get("fly"):
        out.append(Thrown(p, {**c, "dur": dur}))
    if c.get("appear") is not None or c.get("vanish") is not None:
        out.append(Shown(p, {**c, "dur": dur}))
    return [x for x in out if hasattr(x, "pose")]


# ---------- rooms ----------
def shell(wall, low, floor):
    """Three walls, a floor and a ceiling: x -3.6 to 3.6, y up to 3, open towards the camera. Nothing in the shell blocks light."""
    before = set(bpy.data.objects)
    for i in range(12):
        box((.6, 9, .1), mat(floor[i % 2], .6), (-3.3 + .6 * i, -1.5, -.05), bevel=.01)
    for size, loc in (((7.4, .2, 3.6), (0, 3.1, 1.8)), ((.2, 9, 3.6), (-3.7, -1.4, 1.8)), ((.2, 9, 3.6), (3.7, -1.4, 1.8))):
        box(size, mat(wall, .9), loc, bevel=0)
        s = [q + .04 if q < 1 else q for q in size]
        box((s[0], s[1], 1.0), mat(low, .8), (loc[0], loc[1], .5), bevel=0)
        box((s[0] + .03, s[1] + .03, .08), mat("#4A2E20", .7), (loc[0], loc[1], 1.02), bevel=0)
    box((7.4, 9, .1), mat("#3B2A24", .9), (0, -1.4, 3.6), bevel=0)
    for o in set(bpy.data.objects) - before:
        o.visible_shadow = False


def window(x, y, z, night, w=1.2, h=1.3):
    wood = mat("#5A3A28", .8)
    box((w + .2, .1, h + .2), wood, (x, y, z), bevel=.02)
    box((w, .1, h), mat("#35508F", .95, .6) if night else mat("#BDE6FF", .3, 1.4), (x, y - .03, z), bevel=0)
    box((.06, .1, h), wood, (x, y - .06, z), bevel=.01)
    box((w, .1, .06), wood, (x, y - .06, z), bevel=.01)


def drape(x, y, w, color, h=2.3, top=2.75):
    """A curtain with folds."""
    n, v, f = 18, [], []
    for i in range(n + 1):
        k = i / n
        for z in (top, top - h):
            v.append((x - w / 2 + w * k, y + .05 * math.cos(k * math.pi * 9), z))
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
    me = bpy.data.meshes.new("drape")
    me.from_pydata(v, [], f)
    add("drape", me, mat(color, .9))


def bedroom(light_name):
    """Dad's room. Bed at x 1.5 with its foot towards the camera; the space under it is open at y 0.2."""
    shell("#C9B79C", "#8C6A4E", ("#9A6B45", "#8D603D"))
    night = light_name in ("night", "lamp", "fire")
    wood, cloth = mat("#6B4530", .8), mat("#4F7D95", .95)
    for x in (.6, 2.4):
        for y in (.35, 2.8):
            box((.14, .14, 1.0 if y > 1 else .8), wood, (x, y, .5 if y > 1 else .4), bevel=.03)
    box((1.9, 2.55, .14), wood, (1.5, 1.6, .5), bevel=.03)
    box((1.8, .1, .9), wood, (1.5, 2.85, .95), bevel=.05)
    box((1.8, 2.45, .26), mat("#EFE6D6", .95), (1.5, 1.6, .7), bevel=.09)
    box((1.86, 1.7, .3), cloth, (1.5, 1.2, .73), bevel=.1)
    for i in range(6):  # a patched blanket
        box((.34, .34, .02), mat(["#E8B45A", "#C75B45", "#7FA07A"][i % 3], .95), (.95 + .55 * (i % 3), .75 + .6 * (i // 3), .885), (0, 0, .1 * i), bevel=.008)
    box((1.1, .5, .22), mat("#FBF5EA", .95), (1.5, 2.45, .92), bevel=.1)
    window(-1.6, 3.0, 1.9, night)
    for s in (-1, 1):
        drape(-1.6 + s * .8, 2.88, .45, "#C98A4A", 1.7)
    box((.9, .5, 1.5), wood, (-3.05, 2.5, .75), bevel=.03)  # drawers
    for z in (.35, .75, 1.15):
        box((.8, .04, .32), mat("#83573A", .8), (-3.05, 2.24, z), bevel=.02)
        ball(.04, mat("#D9A23A", .3, .1, .3), (-3.05, 2.2, z), n=10)
    box((.5, .05, .4), mat("#D9A23A", .5), (-3.05, 2.4, 1.72), (-.15, 0, 0), bevel=.02)  # a photo: big and small
    box((.4, .05, .3), mat("#CFE8F5", .6), (-3.05, 2.37, 1.72), (-.15, 0, 0), bevel=0)
    for x, h, c in ((-3.12, .2, "#3F5E78"), (-2.97, .13, "#1F8A8C")):
        box((.09, .03, h), mat(c, .8), (x, 2.33, 1.58 + h / 2), (-.15, 0, 0), bevel=.01)
        ball(h * .24, mat("#F0BD96", .8), (x, 2.33, 1.62 + h), n=10)
    box((1.9, 1.5, .02), mat("#A8483C", .95), (-1.3, .7, .01), bevel=0)
    box((1.7, 1.3, .02), mat("#D9A25A", .95), (-1.3, .7, .018), bevel=0)
    return {"homes": [], "bell": None}


def office(light_name):
    """The mayor's office. Fireplace at x -1.7, curtained window at x 0.5, desk at x 2 (y 1.1), door in the left wall at y 0."""
    shell("#5E4A66", "#3F3047", ("#6E4630", "#624029"))
    stone, dark = mat("#A79A9E", .85), mat("#17110F", 1)
    box((2.0, .5, 1.7), stone, (-1.7, 2.8, .85), bevel=.05)
    box((1.2, .5, 1.0), dark, (-1.7, 2.62, .55), bevel=.02)
    box((2.3, .62, .16), mat("#5A3A28", .7), (-1.7, 2.74, 1.75), bevel=.04)
    box((1.3, .4, 1.8), stone, (-1.7, 2.9, 2.7), bevel=.04)
    for s in (-1, 1):
        cone(.06, .06, .75, mat("#6B4630", .9), (-1.7 + s * .22, 2.45, .14), (0, math.pi / 2, .5 * s), n=8)
    for i in range(4):  # medals on show
        cone(.13, .13, .05, mat("#E8B93A", .3, .25, .3), (-2.4 + .46 * i, 2.5, 2.05), (math.pi / 2, 0, 0), n=20)
        box((.1, .03, .2), mat(["#C8372D", "#3F7CAC"][i % 2], .8), (-2.4 + .46 * i, 2.52, 2.2), bevel=.01)
    window(.5, 3.0, 1.75, True, 1.3, 1.7)
    for s in (-1, 1):
        drape(.5 + s * .85, 2.86, .62, "#B4283A", 2.6, 2.85)
    cone(.035, .035, 2.6, mat("#D9A23A", .3, .1, .3), (.5, 2.86, 2.88), (0, math.pi / 2, 0), n=10)
    top, leg = mat("#7A4A2C", .5), mat("#54301C", .7)
    box((1.9, .95, .1), top, (2.1, 1.1, .92), bevel=.03)
    for x in (1.35, 2.85):
        box((.35, .85, .88), leg, (x, 1.1, .44), bevel=.03)
    box((1.2, .06, .6), leg, (2.1, .72, .55), bevel=.02)
    cone(.12, .12, .04, mat("#D9A23A", .3, .1, .3), (2.8, 1.3, .99), n=16)
    cone(.03, .03, .36, mat("#D9A23A", .3, .1, .3), (2.8, 1.3, 1.17), n=10)
    cone(.22, .12, .22, mat("#FFD98A", .5, 3), (2.8, 1.3, 1.42), n=16)
    for z in range(4):  # shelves
        box((.4, 1.9, .07), top, (3.42, 1.7, .9 + .55 * z), bevel=.01)
        r = random.Random(z)
        for i in range(11):
            h = r.uniform(.28, .42)
            box((.24, .11, h), mat(r.choice(["#8A3B3B", "#3F6E8C", "#4C7D5A", "#C7A04A", "#6B4A7E"]), .8), (3.38, .9 + .15 * i, .94 + .55 * z + h / 2), bevel=.01)
    box((.12, 1.3, 2.4), mat("#7A4527", .7), (-3.58, -.1, 1.2), bevel=.03)
    ball(.07, mat("#E8B93A", .3, 0, 1), (-3.48, .38, 1.15))
    box((3.4, 2.1, .02), mat("#7B2335", .95), (.0, .6, .01), bevel=0)
    box((3.1, 1.8, .02), mat("#A8323E", .95), (.0, .6, .018), bevel=0)
    hearth = empty((-1.7, 2.5, .16))
    return {"homes": [], "bell": None, "things": [Fire(hearth, {"wide": .8, "deep": .2, "high": .62, "count": 10, "power": 110, "dur": 1})]}


ROOMS = {"bedroom": bedroom, "office": office}


# ---------- held or worn: called from wardrobe.py, in rig units (1 m = 2.857) ----------
M = 1 / .35


def in_hands(a, c):
    """box, shoe, babyshoe, bucket, ribbon, glove or letter. Any act will do: the hands go to people.GRIP. Big things sit between the hands,
    small ones in front of them, so all of it can be seen. After changing a place or size: make.py --hands."""
    up, what = a.socket["UpperTorso"], c.get("what", "box")
    y, z = c.get("y", 1.3), c.get("z", 2.72)
    if what == "box":
        keepbox(up, (0, y, z), M * .8, c.get("filled", True), c.get("lid"), (0, 0, math.pi), c.get("only"))
    elif what in ("shoe", "babyshoe"):
        tiny = what == "babyshoe"
        shoe(up, (0, y + .5, z + .32), M * (.26 if tiny else .44), "#CFE8F5" if tiny else c.get("color", "#F2EFE6"), "#5B9BD5" if tiny else c.get("trim", "#1F8A8C"), (.2, 0, math.pi * .5))
    elif what == "bucket":
        pail(up, (0, y, z - .45), M)
    elif what == "ribbon":
        ribbon(up, (0, y + .32, z + .5), M * .42, rot=(0, 0, math.pi))
    elif what == "glove":
        glove(up, (0, y + .27, z + .4), M * .42, (0, 0, math.pi))
    elif what == "letter":  # a birthday card, in front of the hands (act show): balloons and a word on the side we see
        p = empty((0, 1.47, 3.06), up)
        p.rotation_euler, p.scale = (.2, 0, 0), [.9] * 3
        box((1.62, .05, 1.16), mat("#FFF6E0", .9), (0, 0, 0), parent=p, bevel=.02)
        box((1.46, .02, 1.0), mat("#8A5A9E", .8), (0, .025, 0), parent=p, bevel=.01)
        box((1.38, .02, .92), mat("#FFF6E0", .9), (0, .035, 0), parent=p, bevel=.01)
        for x, z, col in ((-.36, .16, "#E8505B"), (0, .24, "#F7C948"), (.36, .16, "#37A6E6")):
            box((.022, .02, .3), mat("#6B5A4A", .8), (x * .8, .05, z - .24), (0, x * .5, 0), p, .004)
            ball(.135, mat(col, .6), (x, .06, z), p, scale=(1, .45, 1.15), n=16)
        words(c.get("text", "PARTY"), .3, "#8A5A9E", (0, .052, -.27), (math.pi / 2, 0, math.pi), p)


def baby(a, c):
    """A wrapped baby lying in the left arm: blanket, sleeping head with one curl."""
    up = a.socket["UpperTorso"]
    p = empty((0, 1.34, 3.32), up)
    p.rotation_euler = (0, .28, 0)
    ball(.42, mat("#8CC4E8", .95), (.12, 0, 0), p, scale=(1.75, .95, .85))
    ring(.33, .1, mat("#B9DDF3", .95), (-.5, .02, .08), p, rot=(0, math.pi / 2, 0))
    ball(.31, mat("#F0BD96", .7), (-.62, .02, .1), p)
    ball(.33, mat("#35211B", .9), (-.7, -.03, .14), p, scale=(.85, .95, .95), n=10)


def brush(a, c):
    hand = a.socket["RightHand"]
    b = a.box["RightHand"]
    x = (b[0] + b[1]) / 2
    cone(.06, .05, .9, mat("#A9713F", .7), (x, .55, 2.12), (math.pi / 2, 0, 0), hand, 10)
    box((.42, .14, .2), mat("#8E9BAA", .4, 0, .4), (x, 1.05, 2.12), parent=hand, bevel=.03)
    box((.4, .42, .16), mat(c.get("color", YELLOW), .5), (x, 1.32, 2.12), parent=hand, bevel=.05)


def hairbow(a, c):
    """The florist's ribbon, worn at the side of the head."""
    ribbon(a.socket["Head"], (.56, .1, 5.12), 1.0, rot=(-.1, .45, math.pi - .5))


def medals(a, c):
    """`count` medals pinned in rows on the left of the chest."""
    up, y = a.socket["UpperTorso"], .62
    for i in range(c.get("count", 6)):
        x, z = -.86 + .25 * (i % 3), 3.72 - .42 * (i // 3)
        box((.13, .04, .18), mat(["#C8372D", "#3F7CAC", "#F2EFE6"][i % 3], .8), (x, y, z), parent=up, bevel=.01)
        cone(.105, .105, .05, mat("#F2BE3A", .3, .35, .2), (x, y + .02, z - .17), (math.pi / 2, 0, 0), up, 18)


HELD = {f.__name__: f for f in (in_hands, baby, brush, hairbow, medals)}
