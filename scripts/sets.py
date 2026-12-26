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


# ---------- the alien story: hats, mower, cow, wheat, sign, tape ----------
def foilhat(parent, loc=(0, 0, 0), size=1.0, rot=(0, 0, 0), seed=1):
    """A crumpled cone of kitchen foil, 1.1 high on a base of radius .74 (rig units; about .35 for metres)."""
    r, n, v, f = random.Random(seed), 11, [], []
    rows = [(0, .84), (.07, .74), (.36, .58), (.66, .36), (.92, .17)]
    for z, q in rows:
        for i in range(n):
            a = i * math.tau / n
            k = q * r.uniform(.93, 1.06)
            v.append((k * math.cos(a), k * math.sin(a), z + r.uniform(-.035, .035)))
    v.append((.1, -.05, 1.12))
    for j in range(len(rows) - 1):
        f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    k = (len(rows) - 1) * n
    f += [(k + i, k + (i + 1) % n, len(v) - 1) for i in range(n)]
    me = bpy.data.meshes.new("foil")
    me.from_pydata(v, [], f)
    o = add("foil", me, mat("#C9D3DE", .32, .06, .35), loc, rot, parent, smooth=False)
    o.scale = [size] * 3
    o.modifiers.new("s", "SOLIDIFY").thickness = .03
    return o


def mowerbody(p, k=1.0, bar=(1.55, 2.72), lamp_on=True):
    """A push mower in rig units, going towards +Y; `bar`: how far forward and up the handle is."""
    red, dark, steel = mat("#D8352E", .45), mat("#23232A", .7), mat("#AEB7C2", .4, 0, .35)
    q = empty((0, 0, 0), p)
    q.scale = [k] * 3
    box((1.5, 1.8, .34), red, (0, 3.5, .56), parent=q, bevel=.12)
    box((1.2, .5, .22), red, (0, 4.3, .62), parent=q, bevel=.1)
    cone(.5, .44, .42, dark, (0, 3.5, .94), parent=q, n=20)
    cone(.3, .3, .14, steel, (0, 3.5, 1.2), parent=q, n=20)
    box((.34, .3, .26), steel, (.42, 3.2, .86), parent=q, bevel=.05)
    for s in (-1, 1):
        for y, r in ((2.85, .42), (4.2, .34)):
            cone(r, r, .24, dark, (s * .86, y, r), (0, math.pi / 2, 0), q, 18)
            cone(r * .5, r * .5, .27, mat("#F2EFE6", .6), (s * .86, y, r), (0, math.pi / 2, 0), q, 14)
        a, b = Vector((s * .62, 2.75, .66)), Vector((s * .62, bar[0], bar[1]))
        d = b - a
        o = cone(.055, .055, d.length, steel, (a + b) / 2, parent=q, n=10)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    cone(.075, .075, 1.95, dark, (0, bar[0], bar[1]), (0, math.pi / 2, 0), q, 12)
    if lamp_on:
        cone(.15, .15, .08, mat("#FFF3C4", .4, 9), (0, 4.58, .66), (math.pi / 2, 0, 0), q, 16)
    return q


def cowbody(p, k=1.0, horned=False):
    """A small square cow standing on z=0, 1.35 long, its head at +X and turned to the camera (-Y)."""
    q = empty((0, 0, 0), p)
    q.scale = [k] * 3
    white, black, pink = mat("#F6F1E8", .85), mat("#2B2630", .85), mat("#F0A3A6", .8)
    box((1.0, .56, .54), white, (0, 0, .57), parent=q, bevel=.09)
    for x, z, w, h in ((-.26, .66, .32, .28), (.2, .52, .3, .26)):
        box((w, .585, h), black, (x, 0, z), parent=q, bevel=.07)
    box((.26, .3, .1), pink, (-.2, 0, .29), parent=q, bevel=.04)
    for x in (-.36, .36):
        for y in (-.17, .17):
            box((.17, .17, .34), white, (x, y, .19), parent=q, bevel=.03)
            box((.185, .185, .1), black, (x, y, .05), parent=q, bevel=.02)
    o = box((.035, .035, .42), white, (-.53, 0, .58), (0, .28, 0), q, .01)
    ball(.06, black, (-.59, 0, .36), q, n=10)
    h = empty((.56, -.12, .86), q)
    h.rotation_euler = (.06, 0, .5)
    box((.42, .4, .42), white, (0, 0, 0), parent=h, bevel=.08)
    box((.16, .41, .2), black, (.12, -.004, .11), parent=h, bevel=.05)
    box((.36, .16, .2), pink, (0, -.24, -.12), parent=h, bevel=.06)
    for s in (-1, 1):
        ball(.022, black, (s * .08, -.325, -.1), h, n=8)
        ball(.058, mat("#FFFFFF", .5), (s * .115, -.2, .08), h, n=12, scale=(1, .5, 1.15))
        ball(.034, mat("#17131A", .3), (s * .115, -.228, .075), h, n=10, scale=(1, .5, 1.15))
        box((.2, .07, .11), white if s < 0 else black, (s * .29, 0, .1), (0, s * .35, 0), h, .03)
        cone(.045, .012, .15, mat("#D9C49A", .7), (s * .13, 0, .27), (0, s * .3, 0), h, 8)
    if horned:  # toy antlers, on a string under the chin
        antlers(h, (0, .02, .2), .62)
        for s in (-1, 1):
            box((.02, .045, .52), mat("#FF3B30", .8), (s * .222, .06, -.02), parent=h, bevel=0)
        box((.45, .045, .02), mat("#FF3B30", .8), (0, .06, -.22), parent=h, bevel=0)
    ring(.2, .03, mat("#B8323A", .7), (.44, -.05, .66), q, rot=(0, 1.2, 0))
    ball(.07, mat("#E8B93A", .35, .1, .2), (.5, -.29, .5), q, n=12)
    return q


def mower(p, c):
    q = mowerbody(empty((0, 0, 0), p), .35 * c.get("big", 1))
    q.rotation_euler.z = math.pi  # goes towards the camera
    q.location.y = 3.4 * .35


def tinhat(p, c):
    for i in range(c.get("count", 1)):
        foilhat(p, (.02 * i, 0, .13 * i), .35 * c.get("big", 1.3), (0, .06 * i, i * 2.0), 1 + i)


def stalks(p, w, d, cut, color, tall, dense, seed=6, shade=True):
    """Standing stalks on a patch w x d, except inside `cut`: [x, y, inner radius, outer radius, from angle, to angle] (angles in degrees, optional)."""
    r, v, f, v2, f2 = random.Random(seed), [], [], [], []
    for _ in range(int(w * d * dense)):
        x, y = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2)
        gone = False
        for cx, cy, r0, r1, *arc in cut:
            q = math.hypot(x - cx, y - cy)
            if r0 <= q <= r1:
                a = math.degrees(math.atan2(y - cy, x - cx)) % 360
                gone = gone or not arc or arc[0] <= a <= arc[1]
        if gone:
            continue
        h, b, lx, ly = tall * r.uniform(.8, 1.12), r.uniform(0, 3.1), r.uniform(-.09, .09), r.uniform(-.09, .09)
        dx, dy, k = .02 * math.cos(b), .02 * math.sin(b), len(v)
        v += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + lx + dx, y + ly + dy, h), (x + lx - dx, y + ly - dy, h)]
        f.append((k, k + 1, k + 2, k + 3))
        for t in (0, 1.57):  # the ear: two crossed leaves
            ex, ey, k = .045 * math.cos(b + t), .045 * math.sin(b + t), len(v2)
            v2 += [(x + lx * .8, y + ly * .8, h * .72), (x + lx + ex, y + ly + ey, h * .9), (x + lx * 1.2, y + ly * 1.2, h * 1.14), (x + lx - ex, y + ly - ey, h * .9)]
            f2.append((k, k + 1, k + 2, k + 3))
    for name, vs, fs, col in (("stalks", v, f, color[0]), ("ears", v2, f2, color[1])):
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs, [], fs)
        o = add(name, me, mat(col, .95), parent=p, smooth=False)
        o.visible_shadow = shade and name == "ears"


def wheat(p, c):
    """`wide` x `deep` of ripe wheat, `cut`: where it is mown (see stalks), `high`, `dense` stalks per square metre, `shade`: false = no shadows, for a view from high up; `green`: an overgrown lawn instead."""
    w, d = c.get("wide", 14), c.get("deep", 14)
    green = c.get("green")
    box((w, d, .04), mat("#7FA04A" if green else c.get("ground", "#E3CB83"), .95), (0, 0, .01), parent=p, bevel=0)
    stalks(p, w, d, c.get("cut", []), ("#5F9438", "#86BD4C") if green else ("#C79A35", "#E9B949"), c.get("high", .8), c.get("dense", 70), c.get("seed", 6), c.get("shade", True))


def board(p, c):
    """The town's sign. `text`: number on it ("" = leave it to a `number` prop at the same place); `painted`: the zero is painted on for good."""
    wood, dark, face = mat("#8A5A38", .85), mat("#5E3B26", .9), mat("#F4EBD6", .85)
    for s in (-1, 1):
        box((.15, .15, 3.1), dark, (s * 1.12, .06, 1.55), parent=p, bevel=.03)
    box((2.5, .12, 2.1), wood, (0, 0, 2.15), parent=p, bevel=.05)
    box((2.3, .04, 1.9), face, (0, -.06, 2.15), parent=p, bevel=.02)
    for z, t, size in ((2.9, "DAYS SINCE", .3), (2.6, "OTIS SAW", .34), (2.3, "AN ALIEN", .34)):
        words(t, size, "#3A2A30", (0, -.1, z), (math.pi / 2, 0, 0), p)
    if c.get("text", "0"):
        number(p, {"text": c.get("text", "0"), "painted": c.get("painted")})


def number(p, c):
    if not c.get("painted"):
        box((.24 + .4 * len(c["text"]), .05, .74), mat("#FFFFFF", .7), (0, -.1, 1.66), parent=p, bevel=.03)
    o = words(c["text"], .78, "#D8352E", (0, -.13, 1.66), (math.pi / 2, 0, 0), p)
    o.data.offset = .02
    if c.get("painted"):
        for x, h in ((-.17, .3), (.12, .42), (.2, .22)):  # wet paint running down
            box((.035, .02, h), mat("#D8352E", .5), (x, -.125, 1.42 - h / 2), parent=p, bevel=.01)


def trash(p, c):
    """An open metal bin; `hats`: how many foil hats lie on top."""
    tin, dark = mat("#7E8A98", .5, 0, .3), mat("#4B545F", .6)
    cone(.34, .42, .95, tin, (0, 0, .48), parent=p, n=24)
    for z in (.22, .5, .78):
        ring(.36 + .08 * z, .022, dark, (0, 0, z), p)
    ring(.425, .035, dark, (0, 0, .95), p)
    cone(.4, .4, .02, mat("#1E1A20", 1), (0, 0, .93), parent=p, n=24)
    for i in range(c.get("hats", 0)):
        foilhat(p, (-.13 + .26 * i, -.04 * i, .84 + .1 * i), .42, (.35 - .5 * i, -.5 + .9 * i, i), 1 + i)


def camcorder(p, c):
    dark, grey = mat("#25242C", .6), mat("#5D6270", .5)
    for i in range(3):
        a = math.tau * i / 3 + .5
        o = cone(.028, .028, 1.25, grey, (.2 * math.cos(a), .2 * math.sin(a), .6), parent=p, n=8)
        o.rotation_euler = Vector((-.4 * math.cos(a), -.4 * math.sin(a), 1.2)).to_track_quat("Z", "Y").to_euler()
    box((.26, .46, .3), dark, (0, 0, 1.36), parent=p, bevel=.04)
    cone(.12, .1, .2, grey, (0, -.3, 1.37), (math.pi / 2, 0, 0), p, 18)
    cone(.085, .085, .03, mat("#6FB7E8", .1, .5), (0, -.405, 1.37), (math.pi / 2, 0, 0), p, 18)
    box((.05, .3, .2), grey, (.2, .02, 1.38), parent=p, bevel=.02)
    ball(.032, mat("#FF3020", .4, 8), (.09, -.24, 1.54), p, n=10)


def screen(p, c):
    """A bedsheet cinema, 2.7 wide and 4.4 high above the ground, facing -Y. `image`: a picture from this computer (our own render) shown on it."""
    wood = mat("#5A3A28", .85)
    for s in (-1, 1):
        box((.14, .14, 5.5), wood, (s * 1.5, .05, 2.75), parent=p, bevel=.03)
    box((3.3, .12, .12), wood, (0, .05, 5.35), parent=p, bevel=.03)
    me = bpy.data.meshes.new("sheet")
    me.from_pydata([(-1.35, 0, .85), (1.35, 0, .85), (1.35, 0, 5.25), (-1.35, 0, 5.25)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, q in enumerate(((0, .04), (1, .04), (1, .96), (0, .96))):
        uv.data[i].uv = q
    m = bpy.data.materials.new("sheet")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = .9
    if c.get("image"):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(c["image"], check_existing=True)
        l.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Base Color"].default_value = rgb("#101010")
    else:
        b.inputs["Emission Color"].default_value = rgb("#BFEBD0")
    b.inputs["Emission Strength"].default_value = c.get("glow", 1.3)
    add("sheet", me, m, parent=p, smooth=False)


def veil(color, strength):
    """See-through glow, for a beam of light."""
    m = bpy.data.materials.new("veil")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    n, l = m.node_tree.nodes, m.node_tree.links
    out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    glow, clear, join = (n.new("ShaderNode" + x) for x in ("Emission", "BsdfTransparent", "MixShader"))
    glow.inputs[0].default_value, glow.inputs[1].default_value = rgb(color), 1.6
    join.inputs[0].default_value = strength
    l.new(clear.outputs[0], join.inputs[1])
    l.new(glow.outputs[0], join.inputs[2])
    l.new(join.outputs[0], out.inputs[0])
    return m


class Saucer:
    """A flying saucer hovering at `at`; `beam`: length of the light under it (0 = off)."""
    def __init__(self, p, c):
        self.q = empty((0, 0, 0), p)
        hull, belly = mat("#AEB9C9", .35, 0, .35), mat("#5B6580", .5)
        cone(1.75, .85, .4, hull, (0, 0, .2), parent=self.q, n=32)
        cone(.8, 1.75, .3, belly, (0, 0, -.15), parent=self.q, n=32)
        ball(.72, mat("#8FF0B0", .15, .9), (0, 0, .4), self.q, (1, 1, .85))
        self.lamps = [ball(.12, mat("#FFE27A" if i % 2 else "#7CFFB0", .4, 7), (1.5 * math.cos(i * math.tau / 10), 1.5 * math.sin(i * math.tau / 10), -.02), self.q, n=10) for i in range(10)]
        cone(.5, .5, .06, mat("#D8FFE4", .4, 8), (0, 0, -.31), parent=self.q, n=24)
        if c.get("beam"):
            o = cone(c.get("spread", 1.3), .45, c["beam"], veil("#A8FFC4", .3), (0, 0, -.3 - c["beam"] / 2), parent=self.q, n=32)
            o.visible_shadow = False
            g = light((0, -.4, -c["beam"] * .55), 260, "#A8FFC4", .5)
            g.parent = self.q

    def pose(self, t, u):
        self.q.location = (.12 * math.sin(t * 1.7), 0, .1 * math.sin(t * 2.6))
        self.q.rotation_euler = (.05 * math.sin(t * 2.1), .06 * math.sin(t * 1.6), t * 1.6)

    def moving(self):
        return [self.q]


def sandwich(p, c=None, k=1.0):
    """A thick cheese sandwich, .5 wide, lying flat."""
    q = empty((0, 0, 0), p)
    q.scale = [k * (c or {}).get("big", 1)] * 3
    crust, crumb = mat("#B9783E", .85), mat("#F3DDB0", .9)
    for z in (.06, .27):
        box((.5, .46, .1), crust, (0, 0, z), parent=q, bevel=.045)
        box((.44, .47, .07), crumb, (0, 0, z), parent=q, bevel=.02)
    box((.54, .5, .05), mat("#FFC933", .6), (0, 0, .15), (0, 0, .12), q, .012)
    box((.56, .5, .035), mat("#7CBF4A", .8), (0, 0, .2), (0, 0, -.1), q, .015)
    return q


def snack(p, c):
    cone(.36, .42, .05, mat("#EEF2F6", .4), (0, 0, .025), parent=p, n=24)
    if not c.get("empty"):
        sandwich(p, c).location.z = .05
    else:
        r = random.Random(2)
        for i in range(9):
            box((.03, .03, .02), mat("#D9A25A", .9), (r.uniform(-.22, .22), r.uniform(-.2, .2), .06), (0, 0, i), p, .005)


def cake(p, c):
    """A party cake on a small table."""
    cloth = mat("#F4F1EA", .9)
    cone(.75, .75, .07, cloth, (0, 0, .84), parent=p, n=28)
    cone(.8, .72, .3, cloth, (0, 0, .7), parent=p, n=28)
    cone(.08, .12, .8, mat("#5A3A28", .8), (0, 0, .4), parent=p, n=10)
    cone(.46, .46, .3, mat("#F6E3C8", .8), (0, 0, 1.02), parent=p, n=28)
    cone(.48, .47, .1, mat("#A97BE0", .6), (0, 0, 1.18), parent=p, n=28)
    cone(.3, .3, .24, mat("#F6E3C8", .8), (0, 0, 1.33), parent=p, n=28)
    cone(.32, .31, .09, mat("#A97BE0", .6), (0, 0, 1.47), parent=p, n=28)
    for i in range(5):
        a = i * math.tau / 5
        cone(.02, .02, .17, mat("#FFFFFF", .6), (.2 * math.cos(a), .2 * math.sin(a), 1.6), parent=p, n=8)
        ball(.032, mat("#FFC04A", .4, 7), (.2 * math.cos(a), .2 * math.sin(a), 1.72), p, (1, 1, 1.5), n=8)


def bunting(p, c):
    """Party flags on a string, `wide` metres, hung at `at` z."""
    w, n = c.get("wide", 6), c.get("count", 13)
    for i in range(n):
        x = w * (i / (n - 1) - .5)
        z = 1.1 * (x / w * 2) ** 2 - .9
        me = bpy.data.meshes.new("flag")
        me.from_pydata([(-.17, 0, 0), (.17, 0, 0), (0, 0, -.4)], [], [(0, 1, 2)])
        add("flag", me, mat(["#E8505B", "#F7C948", "#37A6E6", "#8E6BD8", "#59B86B"][i % 5], .8), (x, 0, z), parent=p, smooth=False)
        if i:
            x0 = w * ((i - 1) / (n - 1) - .5)
            a, b = Vector((x0, 0, 1.1 * (x0 / w * 2) ** 2 - .9)), Vector((x, 0, z))
            o = cone(.012, .012, (b - a).length, mat("#F4F1EA", .8), (a + b) / 2, parent=p, n=6)
            o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


class Glow:
    """A small bright light, seen from far away (`size`, `power`); dark until `appear`."""
    def __init__(self, p, c):
        self.p, self.a = p, c.get("appear") or 0
        col = c.get("color", "#FFF3C4")
        ball(c.get("size", .1), mat(col, .4, 14 if col == "#FFF3C4" else 2), (0, 0, 0), p, n=14)
        if c.get("halo"):
            for k in (2.2, 3.6):
                ball(c["size"] * k, veil(col, .16), (0, .1, 0), p, n=20).visible_shadow = False
        self.o = light((0, 0, 0), c.get("power", 60), col, .2)

    def pose(self, t, u):
        self.o.location = self.p.location + Vector((0, -.3, 0 if u >= self.a else -60))

    def moving(self):
        return [self.o]


class Tape:
    """What a home video looks like: red dot, REC, the time and four corners. Hangs right in front of the camera, sized to the frame (1 high, .5625 wide)."""
    def __init__(self, cam, clock="3:07 AM"):
        self.cam, self.p = cam, empty()
        ink, red = mat("#EFFFF2", .5, 1.6), mat("#FF2A1C", .5, 3)
        parts = []
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = sx * .235, sz * .43 - .0
                parts += [box((.06, .005, .001), ink, (x - sx * .0275, z, 0), parent=self.p, bevel=0), box((.005, .035, .001), ink, (x, z - sz * .015, 0), parent=self.p, bevel=0)]
        self.dot = ball(.0115, red, (-.2, .395, 0), self.p, n=14)
        parts += [self.dot]
        for t, x, y, size in (("REC", -.133, .394, .036), (clock, .145, .394, .032)):
            o = words(t, size, "#EFFFF2", (x, y, 0), (0, 0, 0), self.p)
            o.data.materials.clear()
            o.data.materials.append(ink)
            o.data.extrude = 0
            parts.append(o)
        for o in parts:
            o.visible_shadow = False

    def pose(self, t, u):
        c = self.cam.o
        far = .12
        high = far * 36 / c.data.lens
        m = c.rotation_euler.to_matrix()
        self.p.location = c.location + m @ Vector((0, c.data.shift_y * high, -far))
        self.p.rotation_euler, self.p.scale = c.rotation_euler, [high] * 3
        self.dot.scale = [1 if t % 1 < .6 else .001] * 3

    def moving(self):
        return [self.p, self.dot]


# ---------- the circle story: everything round ----------
def trampoline(p, c):
    """Round garden trampoline: jump mat 1.5 across the radius, .55 above the ground."""
    iron = mat("#5D6270", .4, 0, .3)
    cone(1.32, 1.32, .03, mat("#24232C", .8), (0, 0, .55), parent=p, n=48)
    ring(1.45, .13, mat("#2F7FE0", .6), (0, 0, .56), p, (1, 1, .55))
    for i in range(6):
        a = i * math.tau / 6
        cone(.045, .045, .54, iron, (1.42 * math.cos(a), 1.42 * math.sin(a), .27), parent=p, n=8)


class Roundabout:
    """Playground merry-go-round, radius 1.3; `turns` a second."""
    def __init__(self, p, c):
        self.q, self.v = empty((0, 0, 0), p), c.get("turns", .3)
        cone(.2, .2, .22, mat("#3A3036", .7), (0, 0, .11), parent=p, n=16)
        steel = mat("#F2C230", .45)
        cone(1.3, 1.3, .12, mat("#E8505B", .6), (0, 0, .28), parent=self.q, n=48)
        for i in range(6):  # painted slices
            a, b = i * math.tau / 6, (i + .5) * math.tau / 6
            me = bpy.data.meshes.new("slice")
            pts = [(0, 0, 0)] + [(1.24 * math.cos(a + (b - a) * k / 8), 1.24 * math.sin(a + (b - a) * k / 8), 0) for k in range(9)]
            me.from_pydata(pts, [], [(0, k, k + 1) for k in range(1, 9)])
            add("slice", me, mat("#FFF3DC", .7), (0, 0, .345), parent=self.q, smooth=False)
        for i in range(4):
            a = i * math.tau / 4 + .4
            for r in (.45, 1.15):
                cone(.035, .035, .75, steel, (r * math.cos(a), r * math.sin(a), .7), parent=self.q, n=8)
            box((.77, .07, .07), steel, (.8 * math.cos(a), .8 * math.sin(a), 1.08), (0, 0, a), self.q, .03)
        cone(.07, .07, .9, steel, (0, 0, .75), parent=self.q, n=10)
        ball(.12, steel, (0, 0, 1.22), self.q, n=14)

    def pose(self, t, u):
        self.q.rotation_euler.z = t * self.v * math.tau

    def moving(self):
        return [self.q]


def duckling(parent, loc, k=1.0, rot=0.0):
    q = empty(loc, parent)
    q.scale, q.rotation_euler = [k] * 3, (0, 0, rot)
    yellow, beak = mat("#FFD23F", .7), mat("#F28A2E", .6)
    ball(.2, yellow, (0, .03, .13), q, scale=(.9, 1.25, .75), n=16)
    cone(.09, .02, .16, yellow, (0, .3, .2), (-1.1, 0, 0), q, 8)
    ball(.135, yellow, (0, -.17, .37), q, n=16)
    box((.12, .13, .05), beak, (0, -.32, .35), parent=q, bevel=.02)
    for s in (-1, 1):
        ball(.024, mat("#17131A", .3), (s * .075, -.275, .42), q, n=8)
        ball(.11, mat("#F2BC2A", .7), (s * .16, .05, .16), q, scale=(.4, 1.1, .7), n=10)
    return q


class Pond:
    """Duck pond, radius 1.6; `ducks` 0-5. `hole`: true = only the round hole that is left."""
    def __init__(self, p, c):
        r, self.d = random.Random(4), []
        if c.get("hole"):
            cone(1.62, 1.62, .03, mat("#4A3426", .95), (0, 0, .025), parent=p, n=48)
            cone(1.3, 1.3, .02, mat("#33241C", .95), (0, 0, .045), parent=p, n=48)
            ring(1.6, .1, mat("#8A6A48", .95), (0, 0, .03), p, (1, 1, .6))
            return
        cone(1.25, 1.6, .3, mat("#6B4B34", .95), (0, 0, -.1), parent=p, n=48)
        cone(1.55, 1.55, .04, mat("#48B7E8", .12, .25), (0, 0, .07), parent=p, n=48)
        for i in range(17):
            a = i * math.tau / 17
            ball(.24, mat(["#B9B2A6", "#A39B90", "#CFC8BB"][i % 3], .9), (1.62 * math.cos(a), 1.62 * math.sin(a), .07), p, (1.1, .8, .6), (0, 0, a + r.uniform(-.4, .4)), 10)
        for i in range(c.get("ducks", 4)):
            a = .7 + i * math.tau / 4
            self.d.append((duckling(p, (.8 * math.cos(a), .75 * math.sin(a), .06), c.get("big", 1.35), [.5, -.4, .9, -.7, 0][i]), i))
        self.d = [(q, i, q.location.copy()) for q, i in self.d]

    def pose(self, t, u):
        for q, i, at in self.d:
            q.location = at + Vector((.09 * math.sin(t * 1.3 + i * 2), .06 * math.cos(t * 1.1 + i), .025 * math.sin(t * 4 + i)))
            q.rotation_euler.x = .07 * math.sin(t * 4 + i)

    def moving(self):
        return [q for q, *_ in self.d]


def duck(p, c):
    duckling(p, (0, 0, 0), c.get("big", 1.4), math.radians(c.get("face", 20)))


def pie(p, r=.5, square=False, seed=1):
    """A pizza lying flat; r = half its width."""
    q, rnd = empty((0, 0, 0), p), random.Random(seed)
    crust, cheese, red, green = mat("#D29A4E", .85), mat("#FFCF4D", .6), mat("#C8372D", .6), mat("#5F9438", .8)
    if square:
        box((2 * r, 2 * r, .07), crust, (0, 0, .04), parent=q, bevel=.03)
        box((1.72 * r, 1.72 * r, .03), cheese, (0, 0, .075), parent=q, bevel=.01)
    else:
        cone(r, r, .06, crust, (0, 0, .04), parent=q, n=36)
        ring(r * .94, .05 * r / .5, crust, (0, 0, .06), q)
        cone(r * .88, r * .88, .03, cheese, (0, 0, .07), parent=q, n=36)
    for i in range(9):
        a, k = i * 2.4, r * .72 * math.sqrt((i + .5) / 9)
        x, y = k * math.cos(a), k * math.sin(a)
        if square:
            box((.2 * r, .2 * r, .02), red, (1.05 * x, 1.05 * y, .095), (0, 0, 0), q, .004)
        else:
            cone(.13 * r, .13 * r, .02, red, (x, y, .092), parent=q, n=16)
        box((.09 * r, .04 * r, .02), green, (x + .16 * r, y + .1 * r, .095), (0, 0, rnd.uniform(0, 3)), q, .003)
    return q


def pizza(p, c):
    """`big` 1 = 1 m across; `square`; `stand`: held up to the camera; `count`: a stack."""
    for i in range(c.get("count", 1)):
        q = pie(p, .5 * c.get("big", 1), c.get("square"), i + 1)
        q.location = (.03 * math.sin(i * 2.3), .03 * math.cos(i * 1.7), .1 * i)
        if c.get("stand"):
            q.rotation_euler.x = math.radians(c["stand"])


def table(p, c):
    """`wide`, `deep`: a cloth-covered table .85 high. `cloth` color."""
    w, d = c.get("wide", 2.2), c.get("deep", .9)
    box((w, d, .07), mat("#7A5032", .8), (0, 0, .82), parent=p, bevel=.02)
    box((w + .04, d + .04, .3), mat(c.get("cloth", "#F4F1EA"), .9), (0, 0, .72), parent=p, bevel=.02)
    for x in (-1, 1):
        for y in (-1, 1):
            box((.09, .09, .8), mat("#5A3A28", .85), (x * (w / 2 - .12), y * (d / 2 - .12), .4), parent=p, bevel=.02)


def tyre(parent, r=.42, square=False):
    """A car wheel, its axle along X, centred on 0."""
    q = empty((0, 0, 0), parent)
    black, hub, dark = mat("#26252B", .8), mat("#D9DDE2", .4, 0, .3), mat("#7E8792", .5)
    side = (0, math.pi / 2, 0)
    if square:
        box((.3 * r / .42, 1.9 * r, 1.9 * r), black, parent=q, bevel=.05)
        box((.33 * r / .42, 1.0 * r, 1.0 * r), hub, parent=q, bevel=.03)
    else:
        cone(r, r, .28 * r / .42, black, rot=side, parent=q, n=32)
        cone(r * .56, r * .56, .32 * r / .42, hub, rot=side, parent=q, n=24)
    cone(r * .17, r * .17, .37 * r / .42, dark, rot=side, parent=q, n=12)
    for i in range(5):
        a = i * math.tau / 5
        cone(r * .07, r * .07, .34 * r / .42, dark, (0, r * .36 * math.cos(a), r * .36 * math.sin(a)), side, q, 8)
    return q


def wheel(p, c):
    """`count` car wheels: stacked flat, or one standing (`stand`: true). `square`."""
    r = .42 * c.get("big", 1)
    for i in range(c.get("count", 1)):
        q = tyre(p, r, c.get("square"))
        q.location = (0, 0, r) if c.get("stand") else (.04 * math.sin(i * 2), .04 * math.cos(i * 3), .15 * r / .42 + .29 * r / .42 * i)
        if not c.get("stand"):
            q.rotation_euler.y = math.pi / 2


class Truck:
    """Mr. Grubb's little pick-up, its side to the camera, front at -X. `wheels`: "round", "square" or "none" (on crates);
    `drop`: moment all four wheels vanish and it falls onto the ground; `bump`: hops along on square wheels."""
    def __init__(self, p, c):
        self.q, self.drop, self.dur, self.bump, self.w = empty((0, 0, 0), p), c.get("drop"), c["dur"], c.get("bump"), []
        paint, dark, glass = mat(c.get("color", "#3E9C8F"), .5), mat("#2A2A32", .7), mat("#BDE6FF", .15, .3)
        z = .74
        box((3.5, 1.45, .4), paint, (0, 0, z), parent=self.q, bevel=.1)
        box((1.15, 1.4, .8), paint, (-.35, 0, z + .55), parent=self.q, bevel=.14)
        box((.95, 1.44, .42), glass, (-.35, 0, z + .64), parent=self.q, bevel=.05)
        box((.5, 1.2, .42), glass, (-.72, 0, z + .62), parent=self.q, bevel=.06)
        for y in (-.66, .66):
            box((1.45, .12, .34), paint, (1.0, y, z + .33), parent=self.q, bevel=.03)
        box((.12, 1.4, .34), paint, (1.7, 0, z + .33), parent=self.q, bevel=.03)
        box((1.4, 1.2, .05), dark, (1.0, 0, z + .21), parent=self.q, bevel=0)
        box((.12, 1.3, .16), mat("#D9DDE2", .4, 0, .4), (-1.78, 0, z - .12), parent=self.q, bevel=.04)
        for y in (-.5, .5):
            ball(.13, mat("#FFF3C4", .3, 1.2), (-1.74, y, z + .08), self.q, (.5, 1, 1), n=12)
        kind = c.get("wheels", "round")
        for x in (-1.1, 1.1):
            for y in (-.72, .72):
                box((.95, .1, .5), dark, (x, y * .97, z - .1), parent=self.q, bevel=.04)
                if kind == "none":
                    box((.42, .36, .5), mat("#A9713F", .85), (x, y * .8, .25), parent=p, bevel=.03)
                else:
                    o = tyre(self.q, .42, kind == "square")
                    o.location, o.rotation_euler = (x, y, .42), (0, 0, math.pi / 2)
                    self.w.append(o)
        if c.get("spare"):
            o = tyre(self.q, .4)
            o.location, o.rotation_euler = (1.0, -.15, z + .52), (0, .35, 1.2)

    def pose(self, t, u):
        z = roll = 0
        if self.drop is not None:
            k = max(0, t - self.drop * self.dur)
            for i, o in enumerate(self.w):
                o.scale = [1 if k < .04 + .05 * i else .0001] * 3
            z = -.42 * min(1, max(0, k - .12) / .16) ** 2 + (.05 * abs(math.sin((k - .28) * 18)) * math.exp(-(k - .28) * 7) if k > .28 else 0)
        if self.bump:
            z, roll = .13 * abs(math.sin(t * 9)), .05 * math.sin(t * 9)
            for o in self.w:
                o.rotation_euler = (0, 0, math.pi / 2)
                o.rotation_euler.x = -t * 4.5
        self.q.location.z, self.q.rotation_euler.y = z, roll

    def moving(self):
        return [self.q, *self.w]


def dial(parent, r=1.05, square=False):
    """The clock from the tower, facing -Y, centred on 0."""
    q = empty((0, 0, 0), parent)
    rim, face, ink = mat("#7E6A58", .85), mat("#FFF3D0", .5, .15), mat("#1A1012")
    if square:
        box((2 * r, .15, 2 * r), rim, parent=q, bevel=.03)
        box((1.74 * r, .18, 1.74 * r), face, (0, -.02, 0), parent=q, bevel=.02)
    else:
        cone(r, r, .15, rim, rot=(math.pi / 2, 0, 0), parent=q, n=40)
        cone(r * .88, r * .88, .18, face, (0, -.02, 0), (math.pi / 2, 0, 0), q, 40)
    for i in range(12):
        a = i * math.tau / 12
        k = r * .74 / (max(abs(math.sin(a)), abs(math.cos(a))) if square else 1)
        box((.05 * r, .03, (.17 if i % 3 == 0 else .09) * r), ink, (k * math.sin(a), -.12, k * math.cos(a)), (0, a, 0), q, 0)
    for a, l in ((0, .67), (-1.05, .48)):
        box((.08 * r, .05, l * r), ink, (0, -.14, 0), (0, a, 0), q, .01, (0, 0, l * r / 2))
    return q


def clockface(p, c):
    """The tower clock by itself, standing on the ground. `big` (1 = as on the tower), `square`, `lean` degrees back."""
    r = 1.05 * c.get("big", 1)
    q = dial(p, r, c.get("square"))
    q.location.z, q.rotation_euler.x = r * math.cos(math.radians(c.get("lean", 0))), -math.radians(c.get("lean", 0))


def beachball(p, c):
    r = c.get("big", .4)
    ball(r, mat("#FFFFFF", .5), (0, 0, r), p, n=28)
    for i in range(3):
        ball(r * 1.012, mat(["#E8505B", "#37A6E6", "#F7C948"][i], .5), (0, 0, r), p, (.42, 1.0, 1.0), (0, 0, i * math.pi / 3 + .3), 28)


def facade(p, c):
    """Outside of Otis's house, close by, with one real opening in it at x 0. `hole`: "window" (1.5 x 1.5, sill at .95) or "door" (1.2 x 2.2).
    Someone standing .5 behind it looks out. The room behind is warm and lit at night. `base`, `trim`."""
    wall, trim = mat(c.get("base", "#E6DCF2"), .85), mat(c.get("trim", "#5E4A8C"), .8)
    w, x0, z0, z1 = 8, .75, .95, 2.45
    if c.get("hole") == "door":
        x0, z0, z1 = .62, 0, 2.2
    h = 5
    for s in (-1, 1):
        box((w / 2 - x0, .16, h), wall, (s * (x0 + (w / 2 - x0) / 2), 0, h / 2), parent=p, bevel=0)
        box((.12, .24, z1 - z0 + .1), trim, (s * (x0 + .03), -.02, (z0 + z1) / 2), parent=p, bevel=.02)
    box((2 * x0, .16, h - z1), wall, (0, 0, (h + z1) / 2), parent=p, bevel=0)
    box((2 * x0 + .3, .26, .13), trim, (0, -.03, z1 + .04), parent=p, bevel=.02)
    for i in range(12):
        z = .2 + .4 * i
        for s in (-1, 1):
            box((w / 2 - x0 - .1, .18, .018), mat(c.get("line") or ("#4A6F8C" if c.get("winter") else "#B7A9CE"), .9), (s * (x0 + .1 + (w / 2 - x0 - .1) / 2), -.002, z), parent=p, bevel=0)
        if z > z1 + .15:
            box((2 * x0 + .2, .18, .018), mat(c.get("line") or ("#4A6F8C" if c.get("winter") else "#B7A9CE"), .9), (0, -.002, z), parent=p, bevel=0)
    if c.get("winter"):  # snow, a string of lights, a wreath and lit windows
        box((2 * x0 + .5, .4, .12), mat(SNOW, .9), (0, -.08, z1 + .16), parent=p, bevel=.05)
        for i in range(27):
            bulb(p, (-3.9 + .3 * i, -.16, z1 + .62 + .1 * math.cos(i * 1.05)), i, .07, 5 if c["night"] else 1.2)
        for s in (-1, 1):
            q = empty((s * 2.35, -.06, 1.65), p)
            box((1.1, .12, 1.2), trim, parent=q, bevel=.02)
            box((.92, .14, 1.02), mat("#FFB347", .4, 4) if c["night"] else mat("#BDE6FF", .3), parent=q, bevel=0)
            for sz in ((.05, .16, 1.02), (.92, .16, .05)):
                box(sz, trim, parent=q, bevel=0)
            box((1.2, .34, .12), mat(SNOW, .9), (0, -.06, -.62), parent=q, bevel=.05)
            ball(.55, mat(SNOW, .95), (s * 2.3, -.35, 0), p, (2.2, .7, .5), n=16)
    if z0:
        box((2 * x0, .16, z0), wall, (0, 0, z0 / 2), parent=p, bevel=0)
        box((2 * x0 + .4, .4, .1), trim, (0, -.08, z0), parent=p, bevel=.02)
        for s in (-1, 1) if c.get("curtains", True) else ():  # curtains, tied aside
            for k in range(3):
                cone(.1, .07, 1.5, mat("#C9527A", .9), (s * (.7 - .09 * k), .16 + .03 * (k % 2), 1.7), (0, s * .05 * k, 0), p, 10)
    back = mat("#6A4F3E", .9)
    if c.get("outside"):  # seen from inside: night and snow behind the opening
        box((9, .1, 6), mat("#22346E", 1, .5), (0, 4, 2.5), parent=p, bevel=0)
        box((9, 4, .1), mat(SNOW, .9), (0, 2.1, -.03), parent=p, bevel=0)
        pine((-.9, 3.2, 0), 1.0, p)
        return
    box((3.6, .1, 3.4), mat("#C79A6A" if c["night"] else "#8E7560", .9, .25 if c["night"] else 0), (0, 2.6, 1.7), parent=p, bevel=0)
    for s in (-1, 1):
        box((.1, 2.6, 3.4), back, (s * 1.8, 1.35, 1.7), parent=p, bevel=0)
    box((3.6, 2.6, .1), back, (0, 1.35, 3.0), parent=p, bevel=0)
    box((3.6, 2.6, .06), mat("#8D603D", .8), (0, 1.35, .0), parent=p, bevel=0)
    if c["night"]:
        light(Vector(c["at3"]) + Vector((0, 1.9, 2.6)), 45, "#FFC27A", .3)


class Slab:
    """A door in the doorway of a `facade`. `lock`: a padlock and chain on it; `drop`: moment it is broken down and falls towards us."""
    def __init__(self, p, c):
        self.p, self.drop, self.dur = p, c.get("drop"), c["dur"]
        wood = mat(c.get("color", "#3F9C84"), .7)
        box((1.22, .1, 2.18), wood, (0, 0, 1.09), parent=p, bevel=.02)
        for x in (-.28, .28):
            for z in (.6, 1.6):
                box((.42, .04, .78), mat(c.get("panel", "#327C69"), .7), (x, -.055, z), parent=p, bevel=.03)
        if c.get("wreath"):
            ring(.24, .075, mat("#2B7A50", .9), (0, -.12, 1.62), p, rot=(math.pi / 2, 0, 0))
            for i in range(6):
                bulb(p, (.24 * math.cos(i * math.tau / 6), -.2, 1.62 + .24 * math.sin(i * math.tau / 6)), 0, .035, 1)
        ball(.055, mat("#E8B93A", .3, 0, .6), (.47, -.11, 1.05), p)
        if c.get("lock"):
            steel = mat("#AEB7C2", .35, 0, .4)
            for k in range(9):
                ring(.06, .017, steel, (-.52 + .13 * k, -.11, 1.32 - .05 * math.sin(math.pi * k / 8)), p, (1.3, 1, 1), ((math.pi / 2) if k % 2 else .5, 0, 0))
            box((.2, .09, .19), mat("#E8B93A", .35, 0, .4), (0, -.15, 1.13), parent=p, bevel=.03)
            ring(.07, .018, steel, (0, -.15, 1.25), p, rot=(math.pi / 2, 0, 0))

    def pose(self, t, u):
        if self.drop is None:
            return
        k = max(0, t - self.drop * self.dur)
        a = 88 * min(1, k / .3) ** 2 - (7 * abs(math.sin((k - .3) * 16)) * math.exp(-(k - .3) * 8) if k > .3 else 0)
        self.p.rotation_euler.x = math.radians(a)
        self.p.location.z = .08 * min(1, k / .3)

    def moving(self):
        return [self.p]


class Circle:
    """A line drawn on the ground (or, with `up`, in the air facing us): radius `r`, `width`, `color`, `glow`. `when` and `secs`: it is drawn
    from angle `start` round to where it began; without `when` it is simply there."""
    N = 60

    def __init__(self, p, c):
        r, w, self.when, self.secs, self.dur, self.bits = c.get("r", 1.2), c.get("width", .07), c.get("when"), c.get("secs", .5), c["dur"], []
        m, q = mat(c.get("color", "#FFFFFF"), .8, c.get("glow", 0)), empty((0, 0, 0), p)
        if c.get("up"):
            q.rotation_euler.x = math.pi / 2
        for i in range(self.N):
            a = math.radians(c.get("start", -90)) + math.tau * (i + .5) / self.N
            o = box((w, math.tau * r / self.N * 1.12, .02), m, (r * math.cos(a), r * math.sin(a), .035), (0, 0, a), q, 0)
            o.visible_shadow = False
            self.bits.append(o)

    def pose(self, t, u):
        k = 1 if self.when is None else (t - self.when * self.dur) / max(.01, self.secs)
        for i, o in enumerate(self.bits):
            o.scale = [1 if self.when is None or k * self.N > i else .0001] * 3

    def moving(self):
        return self.bits if self.when is not None else []


class Beam:
    """Only the light from above, no ship: `r` radius on the ground, `high`, `power`; `when` it switches on; `out` when it goes out; `color`, `dim` 0-1."""
    def __init__(self, p, c):
        self.q, self.when, self.off, self.dur = empty((0, 0, 0), p), c.get("when"), c.get("out"), c["dur"]
        r, h, col = c.get("r", 1.3), c.get("high", 14), c.get("color", "#BFFFF0")
        for k, f in ((1, 1), (.72, .8)):
            o = cone(r * k, r * k * .62, h, veil(col, c.get("dim", .2) * f), (0, 0, h / 2), parent=self.q, n=40)
            o.visible_shadow = False
        o = cone(r, r, .02, veil(col, .3), (0, 0, .03), parent=self.q, n=48)
        self.l = light((0, 0, 0), c.get("power", 70), col, .6)
        self.at = Vector((0, -.5, min(3.2, h * .4)))
        self.p = p

    def pose(self, t, u):
        on = 1 if self.when is None else min(1, max(0, (t - self.when * self.dur) / .1))
        if self.off is not None and u >= self.off:
            on = 0
        self.q.scale = (max(.0001, on), max(.0001, on), 1)
        self.l.location = self.p.location + self.at + Vector((0, 0, 0 if on else -80))

    def moving(self):
        return [self.q, self.l]


def hay(p, c):
    """`count` square bales, stacked."""
    for i in range(c.get("count", 3)):
        q = empty((.95 * (i % 2) + .2 * (i // 2), .06 * i, .3 + .58 * (i // 2)), p)
        q.rotation_euler.z = .12 * (i % 3 - 1)
        box((.92, .6, .56), mat("#E2B95A", .95), parent=q, bevel=.05)
        for x in (-.22, .22):
            box((.03, .62, .58), mat("#8A5A38", .9), (x, 0, 0), parent=q, bevel=0)


# ---------- Christmas: made for The Fake Santa ----------
SNOW, BULBS = "#F3F8FF", ("#FF4A3D", "#FFD23C", "#3FD06A", "#3E8BFF", "#FF7AC8")


def bulb(parent, loc, i, r=.05, glow=5):
    return ball(r, mat(BULBS[i % 5], .4, glow), loc, parent, n=10)


def antlers(parent, loc, k=1.0, rot=(0, 0, 0)):
    """Two toy antlers on a band, k = about their height in the parent's units."""
    p, m = empty(loc, parent), mat("#8A5A38", .85)
    p.rotation_euler, p.scale = rot, [k] * 3
    for s in (-1, 1):
        cone(.07, .05, .8, m, (s * .42, 0, .36), (0, s * .42, 0), p, 8)
        for x, z, a in ((.44, .42, 1.15), (.52, .62, -.15), (.66, .74, 1.0)):
            cone(.05, .03, .36, m, (s * (x + .06), 0, z + .1), (0, s * a, 0), p, 8)
    return p


def pine(loc, k=1.0, parent=None):
    p = empty(loc, parent)
    p.scale = [k] * 3
    cone(.16, .14, .7, mat("#5A3A28", .9), (0, 0, .35), parent=p, n=8)
    for i in range(4):
        r = 1.05 - .23 * i
        cone(r, .1, 1.05, mat("#2F6B4F", .9), (0, 0, 1.05 + .62 * i), parent=p, n=9, smooth=False)
        cone(r * .72, .06, .62, mat(SNOW, .9), (0, 0, 1.3 + .62 * i), parent=p, n=9, smooth=False)
    return p


def xmastree(p, c):
    """Decorated tree, about 4.6 m at `big` 1."""
    q = empty((0, 0, 0), p)
    q.scale = [c.get("big", 1)] * 3
    cone(.2, .18, .7, mat("#5A3A28", .9), (0, 0, .35), parent=q, n=10)
    k = 0
    for i in range(5):
        r, z = 1.5 - .27 * i, .75 + .72 * i
        cone(r, .12, 1.2, mat("#2B7A50", .85), (0, 0, z + .5), parent=q, n=14, smooth=False)
        for j in range(11 - i * 2):
            a = j * math.tau / (11 - i * 2) + i
            ball(.085, mat(BULBS[k % 5], .3, 3.5 if c["night"] else .9), (r * .95 * math.cos(a), r * .95 * math.sin(a), z + .0), q, n=10)
            k += 1
    for a in range(5):  # star
        box((.13, .1, .5), mat("#FFD23C", .4, 4), (0, 0, 4.75), (0, a * math.tau / 5, 0), q, .01, (0, 0, .2))
    if c["night"]:
        light(Vector(c["at3"]) + Vector((0, -1.9, 1.8)), 90, "#FFC27A", .4)


def giftbox(p, c):
    k, m, r = c.get("big", .6), mat(c.get("color", "#3FA66B"), .6), mat(c.get("ribbon", "#FFD23C"), .5)
    box((k, k, k * .8), m, (0, 0, k * .4), parent=p, bevel=.02)
    box((k * 1.08, k * 1.08, k * .18), m, (0, 0, k * .84), parent=p, bevel=.02)
    for s in ((k * .16, k * 1.11, k * .95), (k * 1.11, k * .16, k * .95)):
        box(s, r, (0, 0, k * .48), parent=p, bevel=0)
    ribbon(p, (0, 0, k * 1.08), k * .62, c.get("ribbon", "#FFD23C"))


def toasterbody(p, k=1.0, toast=True):
    """A chrome toaster .5 wide with two slices in it, standing on z=0. Returns the slices."""
    q = empty((0, 0, 0), p)
    q.scale = [k] * 3
    steel, dark = mat("#B9CEDC", .35, 0, .25), mat("#2B2630", .8)
    box((.52, .3, .34), steel, (0, 0, .2), parent=q, bevel=.07)
    box((.54, .32, .05), dark, (0, 0, .03), parent=q, bevel=.02)
    for y in (-.06, .06):
        box((.36, .045, .02), dark, (0, y, .37), parent=q, bevel=0)
    box((.05, .08, .04), mat("#E8505B", .6), (.285, 0, .27), parent=q, bevel=.01)
    b = empty((0, 0, 0), q)
    if toast:
        for y in (-.06, .06):
            box((.3, .04, .26), mat("#C98540", .9), (0, y, .42), parent=b, bevel=.05)
            box((.24, .045, .19), mat("#F0C27E", .9), (0, y, .42), parent=b, bevel=.04)
    return b


class Toaster:
    """`pop`: moment the toast jumps up."""
    def __init__(self, p, c):
        self.b, self.at, self.dur = toasterbody(p, c.get("big", 1)), c.get("pop"), c["dur"]

    def pose(self, t, u):
        k = 0 if self.at is None else max(0, t - self.at * self.dur)
        self.b.location.z = .1 * min(1, k / .08) + (.16 * abs(math.sin(k * 9)) * math.exp(-k * 4) if k else 0)

    def moving(self):
        return [self.b]


def bikebody(p, k=1.0, color="#E8505B"):
    """A child's bicycle, 1.1 long at k 1, front at -X, side to the camera."""
    q = empty((0, 0, 0), p)
    q.scale = [k] * 3
    m, dark, steel = mat(color, .45), mat("#26252B", .8), mat("#D9DDE2", .4, 0, .3)

    def bar(a, b, r, mm):
        a, b = Vector(a), Vector(b)
        d = b - a
        o = cone(r, r, d.length, mm, (a + b) / 2, parent=q, n=10)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    for x in (-.48, .48):
        ring(.27, .045, dark, (x, 0, .31), q, rot=(math.pi / 2, 0, 0))
        cone(.05, .05, .12, steel, (x, 0, .31), (math.pi / 2, 0, 0), q, 10)
        for i in range(4):
            box((.015, .015, .52), steel, (x, 0, .31), (0, i * math.pi / 4, 0), q, 0)
    for a, b in (((-.48, 0, .31), (-.36, 0, .86)), ((-.38, 0, .74), (.18, 0, .7)), ((-.38, 0, .66), (.04, 0, .3)), ((.04, 0, .3), (.2, 0, .8)), ((.04, 0, .3), (.48, 0, .31)), ((.48, 0, .31), (.18, 0, .7))):
        bar(a, b, .035, m)
    bar((-.35, -.27, .92), (-.35, .27, .92), .028, steel)
    for s in (-1, 1):
        bar((-.35, s * .2, .92), (-.35, s * .3, .92), .042, mat("#FFD23C", .7))
        for i in range(3):  # streamers
            box((.012, .012, .2), mat(BULBS[i], .8), (-.33 + .02 * i, s * .32, .82), (0, .2 * i - .2, 0), q, 0)
    box((.3, .17, .07), dark, (.22, 0, .84), parent=q, bevel=.03)
    cone(.09, .09, .03, steel, (.04, 0, .3), (math.pi / 2, 0, 0), q, 14)
    return q


def bike(p, c):
    bikebody(p, c.get("big", 1), c.get("color", "#E8505B"))


def piano(p, c):
    """Upright piano, keys towards the camera."""
    q = empty((0, 0, 0), p)
    q.scale = [c.get("big", 1)] * 3
    wood, dark = mat("#7A3E2A", .4), mat("#54281C", .5)
    box((1.6, .5, 1.3), wood, (0, .15, .65), parent=q, bevel=.04)
    box((1.7, .6, .08), dark, (0, .15, 1.32), parent=q, bevel=.02)
    box((1.56, .4, .12), wood, (0, -.25, .68), parent=q, bevel=.02)
    box((1.42, .26, .04), mat("#FFFDF4", .5), (0, -.29, .755), parent=q, bevel=0)
    for i in range(14):
        if i % 7 not in (2, 6):
            box((.05, .15, .04), mat("#17131A", .4), (-.62 + .1 * i, -.24, .785), parent=q, bevel=0)
    box((.6, .03, .34), mat("#FFF6E0", .9), (0, -.13, 1.08), (-.12, 0, 0), q, .01)
    for x in (-.7, .7):
        box((.1, .1, .66), dark, (x, -.38, .33), parent=q, bevel=.02)


class Sack:
    """A stuffed sack. `color`, `open`: mouth wide open, `wiggle`: moment something moves inside, `sneeze`: moment it jumps, `loot`: things stick out."""
    def __init__(self, p, c):
        self.q, self.dur, self.w, self.s = empty((0, 0, 0), p), c["dur"], c.get("wiggle"), c.get("sneeze")
        sackbody(self.q, c.get("big", 1), c.get("color", "#A9794B"), c.get("open"), c.get("loot"))

    def pose(self, t, u):
        k = max(0, t - self.w * self.dur) if self.w is not None and u >= self.w else 0
        a = .1 * math.sin(k * 21) * (.5 + .5 * math.sin(k * 5)) if k else 0
        j = 0
        if self.s is not None and u >= self.s:
            d = t - self.s * self.dur
            j = math.exp(-d * 6) * math.sin(min(d * 14, 40))
        self.q.rotation_euler = (0, a + .12 * j, 0)
        self.q.scale = (1 + .16 * j, 1 + .16 * j, 1 - .2 * j)

    def moving(self):
        return [self.q]


def sackbody(p, k=1.0, color="#A9794B", wide=False, loot=False):
    q, m, tie = empty((0, 0, 0), p), mat(color, .95), mat("#E9D9B0", .9)
    q.scale = [k] * 3
    ball(.56, m, (0, 0, .5), q, (1, .92, .95), n=18)
    ball(.4, m, (.1, 0, .82), q, (1, .9, .9), n=16)
    if wide:
        cone(.34, .5, .4, m, (.04, 0, 1.12), parent=q, n=18)
        ring(.5, .06, m, (.04, 0, 1.31), q)
        cone(.47, .47, .02, mat("#2B1B15", 1), (.04, 0, 1.29), parent=q, n=18)
    else:
        cone(.32, .12, .3, m, (.08, 0, 1.2), parent=q, n=12)
        ring(.13, .04, tie, (.08, 0, 1.33), q)
        cone(.1, .27, .24, m, (.08, 0, 1.45), parent=q, n=9, smooth=False)
    box((.26, .03, .26), mat("#D9B07A" if color == "#A9794B" else "#FFFFFF", .95), (-.18, -.5, .45), (.1, .25, -.3), q, .01)
    if loot:
        giftbox(empty((-.12, 0, 1.2), q), {"big": .34})
        ball(.14, mat("#E8505B", .5), (.24, -.05, 1.38), q)
    return q


class Closet:
    """A wardrobe facing us, 1.9 wide, 2.5 high. `open`: moment both doors swing open (0 = already open), `bump`: moment it shakes. Seven marks are scratched inside a door."""
    def __init__(self, p, c):
        self.q, self.dur, self.open, self.bump = empty((0, 0, 0), p), c["dur"], c.get("open"), c.get("bump")
        wood, dark, inner = mat("#6B4530", .7), mat("#4E3022", .8), mat("#3A2620", .95)
        for s in (-1, 1):
            box((.1, 1.0, 2.5), wood, (s * .95, 0, 1.25), parent=self.q, bevel=.02)
        box((2.0, .08, 2.5), inner, (0, .48, 1.25), parent=self.q, bevel=0)
        box((2.1, 1.12, .12), dark, (0, 0, 2.54), parent=self.q, bevel=.03)
        box((2.0, 1.04, .14), dark, (0, 0, .07), parent=self.q, bevel=.02)
        cone(.03, .03, 1.8, mat("#AEB7C2", .4, 0, .3), (0, .1, 2.32), (0, math.pi / 2, 0), self.q, 8)
        self.doors = []
        for s in (-1, 1):
            h = empty((s * .95, -.5, 1.3), self.q)
            box((.94, .07, 2.3), wood, (-s * .47, 0, 0), parent=h, bevel=.02)
            for z in (-.55, .55):
                box((.64, .04, .9), mat("#7E553B", .7), (-s * .47, -.04, z), parent=h, bevel=.02)
            ball(.045, mat("#E8B93A", .3, 0, .6), (-s * .85, -.08, -.05), h)
            if s > 0:
                for i in range(7):
                    box((.03, .02, .3), mat("#FFF6E0", .9, .4), (-.24 - .075 * i, .045, .35), (0, .08 * (i % 3 - 1), 0), h, 0)
            self.doors.append((h, s))
        light(Vector(c["at3"]) + Vector((0, -.15, 2.25)), 16, "#FFC27A", .15)

    def pose(self, t, u):
        k = 0 if self.open is None else 1 if self.open == 0 else smooth((t - self.open * self.dur) / .35)
        for h, s in self.doors:
            h.rotation_euler.z = s * 1.95 * k
        d = t - self.bump * self.dur if self.bump is not None else -1
        self.q.rotation_euler.y = .05 * math.sin(d * 34) * math.exp(-((d % .55) * 7)) if d > 0 else 0

    def moving(self):
        return [self.q, *(h for h, _ in self.doors)]


def notepaper(p, k=1.0):
    """Theo's letter, upright, facing -Y, centred on 0, 1 wide at k 1: his drawing of the fake with the string, and wobbly words."""
    q = empty((0, 0, 0), p)
    q.scale = [k] * 3
    ink, red = "#2B3A6B", mat("#D8352E", .9)
    box((1.0, .02, 1.25), mat("#FFF9E8", .95), parent=q, bevel=.008)
    for i, (t, s) in enumerate((("DEAR SANTA", .125), ("he is a FAKE", .11), ("please come", .11), ("- Theo", .1))):
        words(t, s, ink, ((-.04, .02, -.02, .2)[i], -.014, (.5, -.22, -.38, -.52)[i]), (math.pi / 2, (.03, -.04, .05, -.02)[i], 0), q)
    f = (0, -.02, .13)
    cone(.15, .15, .012, mat("#F0BD96", .9), f, (math.pi / 2, 0, 0), q, 20)
    cone(.17, .02, .2, red, (0, -.022, .33), (0, .15, 0), q, 3, scale=(1, .08, 1))
    cone(.13, .13, .016, mat("#C9D3DE", .9), (0, -.026, .03), (math.pi / 2, 0, 0), q, 12)
    for s in (-1, 1):
        ball(.017, mat("#17131A", .5), (s * .05, -.03, .17), q, n=8)
        box((.012, .02, .2), mat("#17131A", .8), (s * .135, -.034, .13), (0, s * .25, 0), q, 0)  # the string
    return q


def note(p, c):
    notepaper(p, c.get("big", 1))


def mailbox(p, c):
    red = mat("#D8352E", .5)
    box((.12, .12, 1.0), mat("#5A3A28", .9), (0, 0, .5), parent=p, bevel=.02)
    box((.42, .6, .34), red, (0, 0, 1.12), parent=p, bevel=.03)
    cone(.21, .21, .6, red, (0, 0, 1.29), (math.pi / 2, 0, 0), p, 20)
    box((.34, .02, .05), mat("#2B1B15", 1), (0, -.31, 1.2), parent=p, bevel=0)
    box((.04, .04, .3), mat("#FFD23C", .5), (.24, .05, 1.35), parent=p, bevel=.01)
    cone(.24, .24, .5, mat(SNOW, .9), (0, .02, 1.37), (math.pi / 2, 0, 0), p, 20, scale=(1, .55, 1))


class Lights:
    """A string of coloured bulbs from -`wide`/2 to `wide`/2, sagging; the bulbs twinkle."""
    def __init__(self, p, c):
        w, n = c.get("wide", 8), int(c.get("wide", 8) * 2.2)
        self.b = []
        pts = [Vector((-w / 2 + w * i / n, 0, -.5 * (1 - (2 * i / n * (c.get("waves", 2)) % 2 - 1) ** 2))) for i in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            d = b - a
            cone(.018, .018, d.length, mat("#1F3B2C", .9), (a + b) / 2, d.to_track_quat("Z", "Y").to_euler(), p, 6)
        for i, a in enumerate(pts):
            self.b.append(bulb(p, a + Vector((0, -.02, -.09)), i, .075, 5 if c["night"] else 1.2))

    def pose(self, t, u):
        for i, o in enumerate(self.b):
            o.scale = [1 + .22 * math.sin(t * 6 + i * 2.1)] * 3

    def moving(self):
        return self.b


def stagebox(p, c):
    """A wooden platform .5 high with a red skirt."""
    w, d = c.get("wide", 3.4), c.get("deep", 2.2)
    box((w, d, .12), mat("#A9713F", .85), (0, 0, .46), parent=p, bevel=.02)
    box((w - .1, d - .1, .4), mat("#B8283A", .9), (0, 0, .2), parent=p, bevel=0)
    for i in range(int(w * 3)):
        ball(.07, mat("#FFF6E0", .8), (-w / 2 + .17 + i / 3, -d / 2 - .0, .38), p, n=10)


class IceTruck:
    """His "sleigh": an ice cream truck, side to the camera, front at -X, 4.4 long, open at the back (+X) and with a hatch in both sides.
    `drive`: wheels turn, `loot`: the town's things inside, `lamps`: headlights on, `sign`."""
    def __init__(self, p, c):
        self.q, self.w, self.drive = empty((0, 0, 0), p), [], c.get("drive")
        q = self.q
        cream, red, gold, dark = mat("#FBEFDC", .55), mat("#D2303A", .5), mat("#F2C14E", .4, .1), mat("#2A2A32", .7)
        glass = mat("#BDE6FF", .15, .3)
        box((3.1, 1.7, .14), dark, (.65, 0, .6), parent=q, bevel=.02)
        box((3.1, 1.7, .12), cream, (.65, 0, 2.74), parent=q, bevel=.04)
        for s in (-1, 1):
            y = s * .82
            box((3.1, .08, .72), red, (.65, y, .98), parent=q, bevel=.02)
            box((3.1, .08, .16), cream, (.65, y, 2.64), parent=q, bevel=.02)
            for x, w in ((-.72, .36), (1.95, .5)):
                box((w, .08, 1.22), cream, (x, y, 1.96), parent=q, bevel=.02)
            box((3.12, .1, .07), gold, (.65, y, 1.36), parent=q, bevel=.01)
            for i in range(8):  # striped awning over the hatch
                box((.29, .5, .03), red if i % 2 else cream, (-.42 + .29 * i, s * 1.06, 2.54), (s * -.35, 0, 0), q, 0)
            words(c.get("sign", "SLEIGH"), .5, "#FFF6E0", (.62, s * .875, .97), (math.pi / 2, 0, 0 if s < 0 else math.pi), q)
            o = ring(.32, .045, gold, (-2.25, s * .8, .5), q, rot=(math.pi / 2, 0, 0))  # the curl of a sleigh runner
            box((4.2, .06, .09), gold, (.0, s * .92, .19), parent=q, bevel=.02)
        box((.08, 1.7, 2.05), cream, (-.88, 0, 1.7), parent=q, bevel=.02)
        box((1.1, 1.66, .8), red, (-1.4, 0, .95), parent=q, bevel=.12)
        box((.9, 1.6, .85), cream, (-1.28, 0, 1.72), parent=q, bevel=.12)
        box((.12, 1.36, .56), glass, (-1.7, 0, 1.75), (0, -.12, 0), q, .03)
        box((.55, 1.64, .5), glass, (-1.3, 0, 1.76), parent=q, bevel=.05)
        box((.14, 1.6, .16), mat("#D9DDE2", .4, 0, .4), (-1.98, 0, .55), parent=q, bevel=.04)
        lit = mat("#FFF3C4", .3, 9 if c.get("lamps") else 1.2)
        for y in (-.55, .55):
            ball(.15, lit, (-1.95, y, .98), q, (.5, 1, 1), n=14)
        ball(.11, mat("#FF3B30", .4, 3), (-2.0, 0, 1.2), q)  # a red nose
        cone(.06, .34, .95, mat("#D9A05B", .9), (.7, 0, 3.2), parent=q, n=14, smooth=False)
        for r, z, col in ((.46, 3.82, "#F59AB5"), (.36, 4.25, "#FFF6E0")):
            ball(r, mat(col, .7), (.7, 0, z), q)
        ball(.11, mat("#D8352E", .4), (.7, 0, 4.64), q)
        for i in range(10):
            for s in (-1, 1):
                bulb(q, (-.8 + .32 * i, s * .88, 2.7), i, .06, 4 if c["night"] else 1.2)
        for x in (-1.35, 1.35):
            for y in (-.78, .78):
                o = tyre(q, .42)
                o.location, o.rotation_euler = (x, y, .42), (0, 0, math.pi / 2)
                self.w.append(o)
        if c.get("loot"):
            b = empty((0, 0, .67), q)
            piano(empty((-.1, .3, 0), b), {"big": .8})
            k = bikebody(b, .9)
            k.location, k.rotation_euler = (1.2, .35, .0), (.1, 0, .1)
            for i, (x, y, z) in enumerate(((.95, .1, 0), (.75, .5, .0), (-.35, .3, 1.1), (.2, .3, 1.1))):
                giftbox(empty((x, y, z), b), {"big": .36, "color": BULBS[(i + 2) % 5], "ribbon": "#FFF6E0"})
        self.glow = light((0, 0, 0), 75 if c["night"] else 0, "#FFD29A", .3)
        self.glow.parent, self.glow.location = q, (.6, 0, 2.4)
        if c.get("lamps"):
            o = light((0, 0, 0), 160, "#FFE9B0", .3)
            o.parent, o.location = q, (-3.2, 0, 1.0)

    def pose(self, t, u):
        if self.drive:
            for o in self.w:
                o.rotation_euler = (-t * 11, 0, math.pi / 2)
            self.q.location.z = .03 * abs(math.sin(t * 13))

    def moving(self):
        return [self.q, *self.w]


def cart(p, c):
    """A flat wagon, 2.6 long, pulled from its -X end. `loot`."""
    wood, dark = mat("#A9713F", .85), mat("#6B4530", .85)
    box((2.6, 1.4, .12), wood, (0, 0, .62), parent=p, bevel=.02)
    for y in (-.66, .66):
        box((2.6, .07, .22), dark, (0, y, .78), parent=p, bevel=.02)
        box((1.7, .06, .07), dark, (-2.0, y * .62, .85), (0, -.14, 0), p, .01)
    for x in (-.8, .85):
        for y in (-.74, .74):
            q = tyre(p, .36)
            q.location, q.rotation_euler = (x, y, .36), (0, 0, math.pi / 2)
    if c.get("loot"):
        for i, (x, y) in enumerate(((1.0, .35), (1.05, -.3), (-1.0, .4), (-1.02, -.3))):
            giftbox(empty((x, y, .68), p), {"big": .42, "color": BULBS[(i + 2) % 5], "ribbon": "#FFF6E0"})


def moon(p, c):
    r = c.get("big", 4)
    ball(r, mat("#FFF1CC", 1, 1.25), parent=p, n=40)


def pines(p, c):
    """`count` snowy pines in a row, `wide` apart."""
    for i in range(c.get("count", 3)):
        pine((c.get("wide", 2) * (i - (c.get("count", 3) - 1) / 2), .4 * (i % 2), 0), .9 + .25 * (i * 7 % 3), p)


def fence(p, c):
    """A wooden rail fence along Y, `wide` long; `gap` metres are broken out of its middle."""
    m, w, g = mat("#8A5A38", .9), c.get("wide", 12), c.get("gap", 0)
    n = int(w / 1.2)
    for i in range(n + 1):
        y = -w / 2 + 1.2 * i
        if abs(y) >= g / 2:
            box((.14, .14, 1.0), m, (0, y, .5), parent=p, bevel=.02)
            ball(.12, mat(SNOW, .9), (0, y, 1.0), p, (1, 1, .6), n=10)
        if i < n and (abs(y + .6) > g / 2 or not g):
            for z in (.4, .78):
                box((.08, 1.24, .12), m, (0, y + .6, z), parent=p, bevel=.01)
    if g:  # splinters
        for s in (-1, 1):
            box((.08, .8, .11), m, (.25, s * g / 2, .5), (.5 * s, .2, .3 * s), p, .01)


def tracks(p, c):
    """Two tyre tracks in the snow along Y, `long` metres."""
    for s in (-1, 1):
        long = c.get("long", 14)
        box((.3, long, .012), mat("#AFC0E2", .95), (s * .72, long / 2, .004), parent=p, bevel=0)
        for i in range(int(long / .16)):
            box((.24, .05, .02), mat("#8FA4CE", .95), (s * .72, .16 * i, .006), (0, 0, s * .45), p, 0)


class Cow:
    """`big`, `antlers`; `gallop`: legs swing."""
    def __init__(self, p, c):
        self.q, self.g = cowbody(p, c.get("big", 1.2), c.get("antlers")), c.get("gallop")

    def pose(self, t, u):
        self.q.rotation_euler.y = .07 * math.sin(t * 7) if self.g else 0

    def moving(self):
        return [self.q]


class Path:
    """Moves a prop along steps [when, seconds, {"at": [x, y, z], "turn", "tip" (front down), "roll", "scale"}, "in" | "out" | nothing]: "in" speeds up (falling), "out" slows down."""
    def __init__(self, p, c):
        self.p, self.dur, self.steps = p, c["dur"], c["path"]
        self.now = [*p.location, c.get("turn", 0) if not isinstance(c.get("turn"), list) else 0, c.get("tip", 0), c.get("roll", 0), c.get("scale", 1)]

    def pose(self, t, u):
        v = list(self.now)
        for when, secs, to, *how in self.steps:
            k = min(1, max(0, (t - when * self.dur) / max(.01, secs)))
            k = {"in": k * k, "out": 1 - (1 - k) ** 2, "even": k}.get(how[0] if how else "", smooth(k))
            at = list(to.get("at", [])) + v[len(to.get("at", [])):3]
            goal = at + [to.get("turn", v[3]), to.get("tip", v[4]), to.get("roll", v[5]), to.get("scale", v[6])]
            v = [a + (b - a) * k for a, b in zip(v, goal)]
        self.p.location = v[:3]
        self.p.rotation_euler = (math.radians(v[5]), -math.radians(v[4]), math.radians(v[3]))
        self.p.scale = [v[6]] * 3

    def moving(self):
        return [self.p]


PROPS = {"xmastree": xmastree, "gift": giftbox, "toaster": Toaster, "bike": bike, "piano": piano, "sack": Sack, "closet": Closet, "note": note, "mailbox": mailbox,
         "lights": Lights, "stage": stagebox, "icetruck": IceTruck, "cart": cart, "moon": moon, "tracks": tracks, "pines": pines, "fence": fence,
         "trampoline": trampoline, "roundabout": Roundabout, "pond": Pond, "duck": duck, "pizza": pizza, "table": table, "wheel": wheel, "truck": Truck, "clockface": clockface,
         "beachball": beachball, "facade": facade, "slab": Slab, "circle": Circle, "beam": Beam, "hay": hay,
         "house": boardhouse, "fire": Fire, "smoke": Smoke, "splash": Splash, "box": crate, "shoe": trainer, "babyshoe": babyshoe, "ribbon": bow,
         "glove": mitt, "bucket": bucket, "lawn": lawn, "paint": paintpot, "cow": Cow, "mower": mower, "foilhat": tinhat, "wheat": wheat, "board": board,
         "number": number, "bin": trash, "camera": camcorder, "screen": screen, "saucer": Saucer, "sandwich": snack, "cake": cake, "bunting": bunting, "glow": Glow}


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
    if c.get("path") or c.get("tip") or c.get("roll"):
        out.append(Path(p, {"path": [], **c, "dur": dur}))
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


def barn(light_name):
    """Otis's barn seen through its open doors: plank walls, beams, hay, one lamp. x -3.4 to 3.4, back wall at y 3."""
    shell("#8A4B34", "#74402D", ("#B98C55", "#AD8250"))
    beam = mat("#5A3522", .9)
    before = set(bpy.data.objects)
    for i in range(15):
        box((.035, .02, 3.5), mat("#5E3324", .95), (-3.5 + .5 * i, 2.985, 1.8), bevel=0)
    for x in (-3.3, -1.15, 1.15, 3.3):
        box((.2, .2, 3.6), beam, (x, 2.86, 1.8), bevel=.03)
    for z in (1.95, 3.2):
        box((7.2, .16, .2), beam, (0, 2.84, z), bevel=.03)
    for x in (-3.0, 3.0):
        hay(empty((x - .4, 1.9, 0)), {"count": 5})
    for o in set(bpy.data.objects) - before:
        o.visible_shadow = False
    light((0, .6, 3.1), 120, "#FFC27A", .4)
    return {"homes": [], "bell": None}


def void(light_name):
    """Nothing but white light."""
    cone(80, 80, .1, mat("#FFFFFF", 1, .35), (0, 0, -.05), n=48)
    return {"homes": [], "bell": None}


def road(a, b, wide=3.6, pines=0, gap=None):
    """A cleared road from a to b with snow piled along it, tyre marks and a broken centre line. Anything that drives must stay on one. `pines`: from this many metres on, trees along it; `gap`: [from, to] metres without snow on the right-hand side, where another way joins."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d, r = b - a, random.Random(9)
    long, turn = d.length, math.atan2(d.y, d.x)
    p = empty(a)
    p.rotation_euler.z = turn
    box((long, wide, .03), mat("#6F768C", .92), (long / 2, 0, .006), parent=p, bevel=0)
    for s in (-1, 1):
        box((long, .26, .02), mat("#5D6379", .95), (long / 2, s * .74, .016), parent=p, bevel=0)
        for i in range(int(min(long, 44) / .95)):
            if gap and s < 0 and gap[0] < .95 * i < gap[1]:
                continue
            ball(.42, mat(SNOW, .95), (.95 * i + r.uniform(-.1, .1), s * (wide / 2 + .12), 0), p, (1.75, r.uniform(.7, 1.0), r.uniform(.45, .8)), n=12)
        if pines:
            for i in range(9):
                pine((pines + 4.6 * i + r.uniform(-1, 1), s * r.uniform(3.6, 7), 0), r.uniform(1.0, 1.8), p)
    for i in range(int(long / 1.7)):
        box((.8, .11, .02), mat("#E9E4D2", .9), (.8 + 1.7 * i, 0, .02), parent=p, bevel=0)
    return p


def ridge(light_name, keep=lambda x, y: True):
    """High on the snowy mountain: road, pines, peaks behind. Put a `facade` in it for the outside of the fake's barn, or use place "hideout"."""
    cone(160, 160, .2, mat(SNOW, .95), (0, 0, -.1), n=48)
    r = random.Random(12)
    for i, (x, y, k) in enumerate(((-34, 70, 26), (-8, 84, 36), (22, 74, 30), (48, 80, 24), (-58, 80, 28))):
        cone(k * .95, 0, k, mat("#7C8FB5", .95), (x, y, k / 2 - .5), (0, 0, i), None, 7, smooth=False)
        cone(k * .4, 0, k * .43, mat(SNOW, .9), (x, y, k * .795 - .5), (0, 0, i), None, 7, smooth=False)
    for i in range(26):
        s = -1 if i % 2 else 1
        x, y, k = s * r.uniform(4.4, 14), r.uniform(1.5, 30), r.uniform(.9, 1.7)
        if keep(x, y):
            pine((x, y, 0), k)
    for i in range(12):
        ball(1, mat(SNOW, .95), (r.uniform(-9, 9), r.uniform(6, 22), -.25), scale=(r.uniform(.8, 2), 1, .5), n=16)
    return {"homes": [], "bell": None}


def hideout(light_name):
    """The ridge with the fake's red barn standing at y 7, and the road that passes its door (along X at y 2.5, from x 1 to the right)."""
    w = ridge(light_name, lambda x, y: x < 0 or abs(y - 2.5) > 3)
    road((1.0, 2.5), (60, 2.5), gap=[-1, 2.9])
    red, trim = mat("#8A3B34", .9), mat("#F1E4CF", .85)
    box((6, 4.4, 3.4), red, (0, 7, 1.7), bevel=.03)
    for i in range(13):
        box((.03, .04, 3.4), mat("#64282A", .95), (-3 + .5 * i, 4.79, 1.7), bevel=0)
    for s in (-1, 1):
        box((2.5, 4.9, .16), mat("#4A3A40", .9), (s * 2.35, 7, 4.05), (0, s * .95, 0), bevel=.02)
        box((2.2, 4.9, .16), mat("#4A3A40", .9), (s * .92, 7, 5.35), (0, s * .38, 0), bevel=.02)
        box((2.45, 4.8, .14), mat(SNOW, .9), (s * 2.43, 7, 4.13), (0, s * .95, 0), bevel=.05)
        box((2.2, 4.8, .16), mat(SNOW, .9), (s * .95, 7, 5.48), (0, s * .38, 0), bevel=.05)
    v = [(-3, 4.82, 3.4), (3, 4.82, 3.4), (1.85, 4.82, 5.0), (0, 4.82, 5.75), (-1.85, 4.82, 5.0)]
    me = bpy.data.meshes.new("gable")
    me.from_pydata(v, [], [(0, 1, 2, 3, 4)])
    add("gable", me, red, smooth=False)
    box((2.5, .12, 2.5), trim, (0, 4.76, 1.25), bevel=.02)
    for s in (-1, 1):
        box((1.13, .12, 2.36), mat("#9C4A3E", .9), (s * .59, 4.72, 1.2), bevel=.02)
        box((.12, .05, 2.5), trim, (s * .59, 4.65, 1.2), (0, s * .43, 0), bevel=.01)
    box((.9, .1, .8), trim, (0, 4.78, 4.3), bevel=.02)
    box((.7, .1, .6), mat("#FFB347", .4, 5), (0, 4.75, 4.3), bevel=0)
    light((0, 3.4, 3.2), 120, "#FFB35C", .4)
    return w


def cliff(light_name):
    """A mountain road that ends at a cliff: snow for x < 0, nothing but dark for x > 0. The edge is x 0, the road runs along X at y 0, 3.4 wide."""
    r, rock = random.Random(3), mat("#56607E", .95)
    box((60, 60, 30), mat(SNOW, .95), (-30.0, 8, -15), bevel=0)
    for i in range(46):  # the rock face
        z = -.75 - 1.1 * (i // 9) - r.uniform(0, .4)
        box((r.uniform(.5, 1.1), r.uniform(1.6, 2.8), r.uniform(1.0, 1.7)), rock if i % 3 else mat("#475070", .95), (r.uniform(-.25, .05), -9 + 2.6 * (i % 9) + r.uniform(-.5, .5), z - .2), (r.uniform(-.1, .1), r.uniform(-.1, .1), r.uniform(-.15, .15)), bevel=.06)
    box((40, 3.4, .04), mat("#8C93A8", .9), (-20.05, 0, .01), bevel=0)
    box((5.4, 3.0, .03), mat("#9FD8F2", .12, .12), (-3.6, 0, .035), bevel=0)  # the ice
    for y in (-1.8, 1.8):
        for i in range(14):
            ball(.45, mat(SNOW, .95), (-.8 - 1.4 * i, y + r.uniform(-.1, .1), 0), scale=(1.8, .7, .5), n=12)
    for i in range(16):
        pine((-r.uniform(3, 22), r.uniform(5, 26), 0), r.uniform(1, 1.8))
    for i, (x, y, k) in enumerate(((30, 90, 34), (62, 84, 26), (6, 100, 30))):
        cone(k, 0, k * 1.3, mat("#2C3A66", .95), (x, y, -k * .35), (0, 0, i), None, 7, smooth=False)
        cone(k * .3, 0, k * .39, mat("#A9BCE4", .9), (x, y, k * .105), (0, 0, i), None, 7, smooth=False)
    return {"homes": [], "bell": None}


def sky(light_name):
    """Nothing but night air: a few clouds far below."""
    r = random.Random(6)
    m = mat("#2C3A6B", 1)
    for i in range(26):
        ball(r.uniform(3, 7), m, (r.uniform(-40, 40), r.uniform(18, 60), r.uniform(-26, -16)), scale=(1.7, 1, .45), n=20)
    return {"homes": [], "bell": None}


ROOMS = {"ridge": ridge, "hideout": hideout, "cliff": cliff, "sky": sky, "bedroom": bedroom, "office": office, "barn": barn, "void": void}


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
    elif what == "mower":  # rolls on the ground, so it hangs on the whole body, not on the chest
        mowerbody(a.arm)
    elif what == "cow":
        q = cowbody(up, M * .72)
        q.location, q.rotation_euler = (0, 1.42, 1.95), (0, 0, math.pi)
    elif what == "wheel":  # upright in front of the chest, its flat side to us
        q = tyre(up, M * .34)
        q.location, q.rotation_euler = (0, 1.42, 2.75), (0, 0, math.pi / 2)
    elif what == "sandwich":
        q = sandwich(up, None, M * .62)
        q.location, q.rotation_euler = (0, y + .36, z + .12), (.75, 0, math.pi)
    elif what == "toaster":
        q = empty((0, 1.42, 2.45), up)
        q.rotation_euler.z = math.pi
        toasterbody(q, M * .62)
    elif what == "sack":  # held open in front of the chest
        q = sackbody(up, M * .62, c.get("color", "#B8283A"), True)
        q.location, q.rotation_euler = (0, 1.5, 1.7), (0, 0, math.pi)
    elif what == "note":
        q = notepaper(up, 1.5)
        q.location, q.rotation_euler = (0, 1.47, 3.2), (.16, 0, math.pi)
    elif what == "foilhat":
        foilhat(up, (0, y + .5, z + .1), .8, (.25, 0, 0))
    elif what == "clipboard":  # shown to us, by its sides
        p = empty((0, 1.47, 3.06), up)
        p.rotation_euler = (.12, 0, 0)
        box((1.9, .07, 1.75), mat("#8A5A38", .8), (0, 0, 0), parent=p, bevel=.03)
        box((1.5, .02, 1.45), mat("#FFFDF4", .9), (0, .045, -.06), parent=p, bevel=.005)
        box((.6, .1, .18), mat("#AEB7C2", .4, 0, .35), (0, .05, .78), parent=p, bevel=.03)
        for i, (t, size, col) in enumerate(c.get("lines", [["OTIS", .34, "#2B2028"], ["6 YEARS", .3, "#2B2028"], ["PAID: 0", .31, "#D8352E"]])):
            words(t, size, col, (0, .06, .38 - .42 * i), (math.pi / 2, 0, math.pi), p)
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


def foil(a, c):
    """Foil hats: `count` 2 wears one on top of the other."""
    h = a.socket["Head"]
    for i in range(c.get("count", 1)):
        foilhat(h, (.03 * i, -.04 - .02 * i, 4.86 + .4 * i), 1.0, (.07 + .05 * i, -.07 * i, 2.2 * i), 1 + i)


def partyhat(a, c):
    h = a.socket["Head"]
    cone(.42, .02, .9, mat(c.get("color", "#E8505B"), .7), (0, -.02, 5.45), (.08, 0, 0), h, 20)
    ring(.4, .05, mat("#FFF6E0", .8), (0, 0, 5.04), h)
    ball(.1, mat("#F7C948", .8), (0, -.06, 5.92), h, n=10)


def straws(a, c):
    """Bits of wheat stuck in hair and clothes."""
    r, m = random.Random(5), mat("#E9B949", .9)
    for part, spots in (("Head", ((-.3, .52, 4.98), (.42, .42, 5.0), (.1, .6, 5.02))), ("UpperTorso", ((-.5, .56, 3.55), (.35, .56, 3.1), (.62, .56, 3.7), (-.2, .56, 2.8)))):
        for x, y, z in spots:
            cone(.03, .02, .55, m, (x, y, z), (r.uniform(-.5, .2), r.uniform(-1.3, 1.3), 0), a.socket[part], 6)


def visitor(a, c):
    """What makes someone a visitor: big black eyes, two feelers, three thick fingers on each hand."""
    h, skin, ink = a.socket["Head"], mat(c["color"], .6), mat("#0D0B12", .12)
    for s in (-1, 1):
        o = ball(.215, ink, (s * .265, .53, 4.4), h, (1, .34, 1.32), (0, s * .38, -s * .42), 24)
        ball(.045, mat("#FFFFFF", .4, 1.5), (s * .265 + .05, .62, 4.53), h, (1, .5, 1), n=10)
        cone(.035, .03, .5, skin, (s * .24, 0, 5.28), (0, s * .32, 0), h, 8)
        ball(.095, mat("#D6FF7A", .5, 1.2), (s * .33, 0, 5.54), h, n=12)
    for side in ("Right", "Left"):
        b, up = a.box[side + "Hand"], a.socket[side + "Hand"]
        x, w = (b[0] + b[1]) / 2, b[1] - b[0]
        for i in (-1, 0, 1):
            o = cone(.1, .115, .42, skin, (x + i * w * .36, 0, b[4] - .14), (0, i * .2, 0), up, 12)
            ball(.125, skin, (x + i * (w * .36 + .05), 0, b[4] - .36), up, n=12)


def stick(a, c):
    """A long stick in the right hand, its tip on the ground in front: for drawing (act scribe)."""
    hand, b = a.socket["RightHand"], a.box["RightHand"]
    cone(.05, .09, 3.0, mat("#8A5A38", .85), ((b[0] + b[1]) / 2, 1.0, 1.95), (1.95, 0, 0), hand, 8)


def mount(a, c):
    """The cow this person rides (act `saddle`): it moves with them. `big`, `antlers`."""
    q = cowbody(a.arm, M * c.get("big", 1.6), c.get("antlers"))
    q.location, q.rotation_euler = (0, .1, .95 - .84 * M * c.get("big", 1.6)), (0, 0, math.pi / 2)


def backsack(a, c):
    """A full sack over the right shoulder. `sneeze`: moment it jumps."""
    q = empty((.62, -1.25, 1.45), a.socket["UpperTorso"])
    sackbody(q, M * .72, c.get("color", "#A9794B"))
    cone(.09, .09, 1.5, mat(c.get("color", "#A9794B"), .95), (.72, -.05, 4.1), (1.35, 0, 0), a.socket["UpperTorso"], 8)
    when = c.get("sneeze")
    if when is not None:
        def jump(o, t, u):
            d = t - when * a.dur
            j = math.exp(-d * 6) * math.sin(min(d * 14, 40)) if d > 0 else 0
            o.scale = (1 + .22 * j, 1 + .22 * j, 1 - .2 * j)
        a.live.append((q, jump))


def ropelights(a, c):
    """Tied up in glowing Christmas lights, arms at the sides (act `bound`)."""
    up = a.socket["UpperTorso"]
    k = 0
    for i, z in enumerate((2.55, 2.95, 3.35, 3.7)):
        q = empty((0, 0, z), up)
        q.rotation_euler = (.07 * (-1) ** i, .1 * (-1) ** i, 0)
        ring(1, .045, mat("#1F3B2C", .9), parent=q, scale=(1.86, .98, 1))
        for j in range(15):
            b = j * math.tau / 15 + i * .4
            bulb(q, (1.9 * math.cos(b), 1.03 * math.sin(b), -.03), k, .11, 5)
            k += 1


def fakebeard(a, c):
    """A cotton beard on a string. `down`: hangs under the chin; `tug`: moment it is pulled off the face and snaps back; `caught`: the string runs straight up."""
    h, wool, line = a.socket["Head"], mat("#F4F4F0", 1), mat("#FF3B30", .7, .5)
    b = empty((0, .6, 4.03 - (.5 if c.get("down") else 0)), h)
    r, strings = random.Random(4), []
    for i in range(17):
        x = r.uniform(-.42, .42)
        z = r.uniform(-.72, -.02) * (1 - abs(x) * .9)
        ball(r.uniform(.13, .2), wool, (x, .08 + r.uniform(-.03, .07) - abs(x) * .3, z), b, n=10)["beard"] = 1
    for s in (-1, 1):
        ball(.13, wool, (s * .15, .1, .08), b, (1.4, .6, .6), n=10)["beard"] = 1
        if c.get("caught"):  # pulled tight: from the beard up past the outside of the brim, then together at the hook above the hat
            top = c.get("top", 8.2)
            for p, q in zip(way := [Vector(x) for x in ((s * .46, .66, 3.98), (s * .97, .42, 4.8), (s * .95, .36, 5.08), (s * .03, .1, top))], way[1:]):
                o = cone(.036, .036, (q - p).length + .02, line, (p + q) / 2, parent=h, n=6)
                o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
                o["string"] = 1
        else:
            def stretch(o, t, u, s=s):
                p, q = Vector((s * .62, .36, 4.8)), b.location + Vector((s * .4, .04, 0))
                d = p - q
                o.location, o.scale = (p + q) / 2, (1, 1, d.length)
                o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            o = cone(.036, .036, 1, line, parent=h, n=6)
            stretch(o, 0, 0)
            strings.append((o, stretch))
    when = c.get("tug")
    if when is not None:
        base = b.location.copy()

        def pull(o, t, u):
            d = t - when * a.dur
            y = 0 if d < 0 else .75 * smooth(d / .3) if d < .5 else .75 * math.exp(-(d - .5) * 9) * math.cos((d - .5) * 26)
            o.location = base + Vector((0, max(-.04, y), -.35 * max(0, y)))
        a.live.append((b, pull))
        a.live += strings


def headantlers(a, c):
    antlers(a.socket["Head"], (0, 0, 5.0), .95)


def whiskers(a, c):
    """Real Santa: a puffy moustache and bushy white brows."""
    h, m = a.socket["Head"], mat(c.get("color", "#FAFAF6"), .95)
    for s in (-1, 1):
        ball(.17, m, (s * .14, .66, 4.16), h, (1.25, .62, .66), n=18)
        ball(.12, m, (s * .33, .62, 4.12), h, (1.3, .6, .62), n=16)
        b = ball(.12, m, (s * .3, .67, 4.62), h, (1.6, .4, .5), n=16)
        b.rotation_euler = (0, s * -.14, 0)


def belly(a, c):
    ball(.92, mat(c["color"], .85), (0, .3, 2.95), a.socket["UpperTorso"], (1.02, .72, .82), n=26)
    ring(.93, .1, mat("#1F1A20", .5), (0, .3, 2.68), a.socket["UpperTorso"], (1.02, .74, 1.2))
    box((.4, .1, .34), mat("#F2BE3A", .35, .25, .2), (0, 1.02, 2.68), parent=a.socket["UpperTorso"], bevel=.04)


HELD = {f.__name__: f for f in (mount, backsack, ropelights, fakebeard, headantlers, belly, whiskers, in_hands, stick, baby, brush, hairbow, medals, foil, partyhat, straws, visitor)}
