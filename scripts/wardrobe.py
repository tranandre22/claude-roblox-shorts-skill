"""Blender side: clothes and props that sit on the rig. Everything is modelled in rig units on the resting rig:
feet at z=0, hips 2.0-2.4, chest 2.4-4.0, head 3.9-5.1 (radius .6), front = +Y, the character's right = +X.

A piece is a function (actor, color settings) listed in PIECES; outfits.json and cast.json switch pieces on by name.
"""
import math
import random

from mathutils import Matrix, Vector

import bpy

from face import radius
from sets import HELD
from shapes import add, ball, box, cone, empty, mat, ring


def tube(points, widths, thick, m, parent, side=None, n=10, k=8, flat_tip=False):
    """A tapered, curved lock or strap along 3 control points."""
    p = [Vector(q) for q in points]
    v, f = [], []
    for i in range(n + 1):
        t = i / n
        c = p[0] * (1 - t) ** 2 + p[1] * 2 * t * (1 - t) + p[2] * t * t
        d = ((p[1] - p[0]) * (1 - t) + (p[2] - p[1]) * t).normalized()
        a = Vector(side) if side else d.cross(Vector((c.x, c.y, (c.z - 4.5) * .7)))
        a = (a - d * a.dot(d))
        a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))
        b = d.cross(a)
        w = (widths[0] + (widths[1] - widths[0]) * t) if flat_tip else widths[0] * (1 - t ** 1.7) + widths[1] * t
        for j in range(k):
            q = j * math.tau / k
            v.append(c + a * math.cos(q) * w + b * math.sin(q) * w * thick)
    for i in range(n):
        for j in range(k):
            f.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
    f += [tuple(range(k))[::-1], tuple(range(n * k, n * k + k))]
    me = bpy.data.meshes.new("tube")
    me.from_pydata(v, [], f)
    return add("tube", me, m, parent=parent)


def dome(m, parent, low, grow=.06, top=0):
    """A cap over the head. low(angle) gives the edge height; angle 90 degrees is the front."""
    A, B, v, f = 56, 12, [], []
    for i in range(A):
        a = i * math.tau / A
        z0 = low(math.degrees(a) % 360)
        for j in range(B + 2):
            if j == 0:
                r, z = radius(z0) - .02, z0
            else:
                t = (j - 1) / B
                if t < .45:
                    z = z0 + (4.8 - z0) * t / .45 if z0 < 4.8 else z0
                    r = radius(z) + grow
                else:
                    q = (t - .45) / .55 * math.pi / 2
                    z = max(z0, 4.8 + (.3 + grow + top) * math.sin(q) ** .9)
                    r = (.6 + grow) * math.cos(q) ** .55 if q < 1.57 else .001
            v.append((r * math.cos(a), r * math.sin(a), z))
    K = B + 2
    for i in range(A):
        for j in range(K - 1):
            f.append((i * K + j, (i + 1) % A * K + j, (i + 1) % A * K + j + 1, i * K + j + 1))
    me = bpy.data.meshes.new("dome")
    me.from_pydata(v, [], f)
    return add("dome", me, m, parent=parent)


def shell(b, m, parent, grow, z0, z1, gap=0, wall=.05):
    """Cloth around a body part, open at the front by `gap` rig units."""
    x0, x1, y0, y1 = b[0] - grow, b[1] + grow, b[2] - grow, b[3] + grow
    h, z = z1 - z0, (z0 + z1) / 2
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    box((w, wall, h), m, (cx, y0, z), parent=parent, bevel=.02)
    for x in (x0, x1):
        box((wall, d + wall, h), m, (x, cy, z), parent=parent, bevel=.02)
    if gap <= 0:
        box((w, wall, h), m, (cx, y1, z), parent=parent, bevel=.02)
    elif gap < w:
        q = (w - gap) / 2
        for s in (-1, 1):
            box((q, wall, h), m, (cx + s * (w - q) / 2, y1, z), parent=parent, bevel=.02)


def at(deg, z, out=0):
    a, r = math.radians(deg), radius(z) + .06 + out
    return Vector((r * math.cos(a), r * math.sin(a), z))


# ---------- clothes and props ----------
def hood(a, c):
    m, up = mat(c["color"], .85), a.socket["UpperTorso"]
    ring(.62, .15, m, (0, -.04, 3.98), up, (1.05, .95, .85), (-.12, 0, 0))
    ball(.46, m, (0, -.58, 3.9), up, (1.25, .62, .85))
    for s in (-1, 1):
        box((.045, .045, .5), mat(c.get("cord", "#F2EFE6"), .9), (s * .2, .555, 3.6), parent=up, bevel=.02)
        ball(.045, mat(c.get("cord", "#F2EFE6"), .9), (s * .2, .555, 3.34), up, n=10)


def collar(a, c):
    m, up = mat(c["color"], .8), a.socket["UpperTorso"]
    for s in (-1, 1):
        o = box((.44, .06, .2), m, (s * .24, .56, 3.93), (-.25, -s * .5, s * .12), up, .025)
        o.name = "collar"
    ring(.55, .07, m, (0, -.02, 4.0), up, (1.05, .9, .9))


def lapels(a, c):
    m, up = mat(c["color"], .7), a.socket["UpperTorso"]
    for s in (-1, 1):
        box((.26, .05, .95), m, (s * .36, .53, 3.52), (0, -s * .3, 0), up, .02)
        box((.3, .05, .16), m, (s * .5, .54, 3.72), (0, -s * .75, 0), up, .02)


def buttons(a, c):
    n = c.get("count", 3)
    for i in range(n):
        cone(.055, .055, .04, mat(c["color"], .3, .15, .3), (c.get("x", 0), .52, 3.4 - i * .85 / n), (math.pi / 2, 0, 0), a.socket["UpperTorso"], 16)


def jacket(a, c):
    """Open jacket or long coat: `length` is how far it hangs under the waist."""
    m, b = mat(c["color"], .75), a.box["UpperTorso"]
    shell(b, m, a.socket["UpperTorso"], .05, 2.42, 3.97, c.get("gap", .7))
    n = c.get("length", .3)
    shell(a.box["LowerTorso"], m, a.socket["LowerTorso"], .07, 2.4 - n, 2.44, c.get("gap", .7) + .1)


def cuffs(a, c):
    for side in ("Right", "Left"):
        b = a.box[side + "LowerArm"]
        z = c.get("z", 2.42)
        box((b[1] - b[0] + .08, b[3] - b[2] + .08, c.get("tall", .18)), mat(c["color"], .8), ((b[0] + b[1]) / 2, 0, z), parent=a.socket[side + "LowerArm"], bevel=.03)


def boots(a, c):
    for side in ("Right", "Left"):
        b = a.box[side + "LowerLeg"]
        x, w, d = (b[0] + b[1]) / 2, b[1] - b[0], b[3] - b[2]
        box((w + .06, d + .06, .5), mat(c["color"], .6), (x, 0, .56), parent=a.socket[side + "LowerLeg"], bevel=.04)
        box((w + .1, d + .1, .12), mat(c.get("trim", c["color"]), .6), (x, 0, .8), parent=a.socket[side + "LowerLeg"], bevel=.03)
        box((w + .06, d + .2, .3), mat(c["color"], .6), (x, .06, .15), parent=a.socket[side + "Foot"], bevel=.05)


def shoes(a, c):
    for side in ("Right", "Left"):
        b = a.box[side + "Foot"]
        x, w = (b[0] + b[1]) / 2, b[1] - b[0]
        box((w + .04, 1.14, .26), mat(c["color"], .6), (x, .05, .17), parent=a.socket[side + "Foot"], bevel=.07)
        box((w + .07, 1.18, .09), mat(c.get("sole", "#F4F1EA"), .7), (x, .05, .045), parent=a.socket[side + "Foot"], bevel=.03)
        for i in range(2):
            box((w * .5, .06, .03), mat(c.get("sole", "#F4F1EA"), .8), (x, .28 + .13 * i, .3), parent=a.socket[side + "Foot"], bevel=.01)


def skirt(a, c):
    """`pleats`: number of folds, for a school or street skirt."""
    m, h, n = mat(c["color"], .85), c.get("length", .75), c.get("pleats", 0)
    if n:
        v, f, N = [], [], n * 2
        for z, r in ((2.44, 1.08), (2.3, 1.12), (2.42 - h, 1.45)):
            for i in range(N):
                q, k = i * math.tau / N, r - (.09 * (r - 1.06) / .37 if i % 2 else 0)
                v.append((k * math.cos(q), k * .76 * math.sin(q), z))
        for j in (0, 1):
            f += [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for i in range(N)]
        for w, top in ((m, None), (mat(c["trim"], .85), 1)) if c.get("trim") else ((m, None),):
            me = bpy.data.meshes.new("skirt")
            if top:  # a stripe just above the hem
                k = .16 / (h - .12)
                low = [Vector(v[2 * N + i]) for i in range(N)]
                up = [q.lerp(Vector(v[N + i]), k * 1.7) for i, q in enumerate(low)]
                low = [q.lerp(Vector(v[N + i]), k * .7) for i, q in enumerate(low)]
                grow = lambda q: (q.x * 1.012, q.y * 1.012, q.z)
                me.from_pydata([grow(q) for q in up + low], [], [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)])
            else:
                me.from_pydata(v, [], f)
            add("skirt", me, w, parent=a.socket["LowerTorso"], smooth=False)
        return
    o = cone(1.42, 1.06, h, m, (0, 0, 2.42 - h / 2), parent=a.socket["LowerTorso"], n=14, scale=(1, .76, 1), smooth=False)
    o.rotation_euler.z = math.pi / 14
    if c.get("trim"):
        cone(1.45, 1.40, .1, mat(c["trim"], .85), (0, 0, 2.44 - h), (0, 0, math.pi / 14), a.socket["LowerTorso"], 14, scale=(1, .76, 1), smooth=False)


def belt(a, c):
    low = a.socket["LowerTorso"]
    box((2.08, 1.08, .2), mat(c["color"], .6), (0, 0, 2.33), parent=low, bevel=.03)
    if c.get("buckle"):
        box((.36, .06, .28), mat(c["buckle"], .3, .12, .3), (0, .56, 2.33), parent=low, bevel=.03)
        box((.2, .04, .13), mat(c["color"], .6), (0, .59, 2.33), parent=low, bevel=.01)


def apron(a, c):
    m = mat(c["color"], .85)
    box((1.25, .05, 1.1), m, (0, .53, 3.0), parent=a.socket["UpperTorso"], bevel=.02)
    box((1.6, .05, .95), m, (0, .56, 1.98), parent=a.socket["LowerTorso"], bevel=.02)
    box((.7, .04, .34), mat(c.get("trim", c["color"]), .85), (0, .565, 2.86), parent=a.socket["UpperTorso"], bevel=.02)
    for s in (-1, 1):
        box((.1, 1.1, .05), m, (s * .55, 0, 4.0), parent=a.socket["UpperTorso"], bevel=.01)
        box((.1, .05, .5), m, (s * .55, .53, 3.76), parent=a.socket["UpperTorso"], bevel=.01)


def straps(a, c):
    """Overall straps with a bib."""
    m, up = mat(c["color"], .85), a.socket["UpperTorso"]
    box((1.2, .05, .8), m, (0, .53, 2.82), parent=up, bevel=.02)
    for s in (-1, 1):
        for y in (-.52, .52):
            box((.2, .05, 1.0 if y > 0 else 1.6), m, (s * .5, y, 3.5 if y > 0 else 3.2), parent=up, bevel=.01)
        box((.2, 1.08, .05), m, (s * .5, 0, 4.0), parent=up, bevel=.01)
        cone(.08, .08, .05, mat(c.get("button", "#E8B93A"), .3, .1, .3), (s * .5, .57, 3.15), (math.pi / 2, 0, 0), up, 14)


def scarf(a, c):
    m, up = mat(c.get("color", "#D42A2A"), .9), a.socket["UpperTorso"]
    ring(.62, .17, m, (0, 0, 4.03), up, (1.08, .96, .9), (-.05, 0, 0))
    ring(.58, .14, mat(c.get("shade", "#B81F22"), .9), (0, .03, 3.88), up, (1.1, .98, .8), (.08, .05, 0))
    d = actor_tail = a.dangle(up, (-.36, .62, 3.9), 6)
    box((.36, .1, .75), m, parent=d, move=(0, 0, -.35), bevel=.04)
    e = a.dangle(actor_tail, (0, 0, -.7), 5)
    box((.36, .1, .62), m, parent=e, move=(0, 0, -.28), bevel=.04)
    for z in (-.38, -.5):
        box((.37, .11, .055), mat("#F6E7D0", .9), parent=e, move=(0, 0, z), bevel=.01)


def cape(a, c):
    m, up = mat(c["color"], .8), a.socket["UpperTorso"]
    ring(.6, .1, mat(c.get("trim", c["color"]), .6), (0, 0, 4.0), up, (1.05, .92, .9))
    d = up
    for i, (w0, w1) in enumerate(((1.9, 2.1), (2.1, 2.3), (2.3, 2.45))):
        d = a.dangle(d, (0, -.56, 3.96) if i == 0 else (0, 0, -.95), 5 - i * .8)
        x0, x1, z = w0 / 2, w1 / 2, -1.0
        me = bpy.data.meshes.new("cape")
        me.from_pydata([(-x0, 0, 0), (x0, 0, 0), (x1, 0, z), (-x1, 0, z), (0, -.12, 0), (0, -.12, z)], [], [(0, 4, 5, 3), (4, 1, 2, 5)])
        o = add("cape", me, m, parent=d, smooth=False)
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness = .05


def tie(a, c):
    up = a.socket["UpperTorso"]
    box((.2, .08, .16), mat(c["color"], .7), (0, .55, 3.88), parent=up, bevel=.03)
    me = bpy.data.meshes.new("tie")
    me.from_pydata([(-.08, 0, 3.82), (.08, 0, 3.82), (.16, 0, 2.95), (0, 0, 2.75), (-.16, 0, 2.95)], [], [(0, 4, 3, 2, 1)])
    add("tie", me, mat(c["color"], .7), (0, .54, 0), parent=up, smooth=False).modifiers.new("s", "SOLIDIFY").thickness = -.05


def bow(a, c):
    up = a.socket[c.get("on", "UpperTorso")]
    x, y, z = c.get("at", [0, .58, 3.82])
    k = c.get("size", 1)
    for s in (-1, 1):
        cone(.17 * k, .05 * k, .3 * k, mat(c["color"], .7), (x + s * .17 * k, y, z), (0, -s * math.pi / 2, 0), up, 12, scale=(1, .6, 1))
    ball(.085 * k, mat(c["color"], .7), (x, y + .03, z), up)


def pads(a, c):
    """Shoulder armour."""
    for side in ("Right", "Left"):
        b = a.box[side + "UpperArm"]
        x = (b[0] + b[1]) / 2
        w = b[1] - b[0]
        box((w + .2, 1.16, .3), mat(c["color"], .35, 0, .35), (x, 0, 3.9), parent=a.socket[side + "UpperArm"], bevel=.09)
        box((w + .12, 1.08, .18), mat(c.get("trim", c["color"]), .4, 0, .3), (x, 0, 3.7), parent=a.socket[side + "UpperArm"], bevel=.05)


def plate(a, c):
    m, up = mat(c["color"], .35, 0, .35), a.socket["UpperTorso"]
    box((1.9, .16, 1.15), m, (0, .5, 3.3), parent=up, bevel=.07)
    box((1.9, .16, 1.15), m, (0, -.5, 3.3), parent=up, bevel=.07)
    box((.1, .06, 1.0), mat(c.get("trim", c["color"]), .4, .05, .3), (0, .6, 3.3), parent=up, bevel=.02)


def backpack(a, c):
    m, up = mat(c["color"], .85), a.socket["UpperTorso"]
    box((1.25, .5, 1.3), m, (0, -.78, 3.2), parent=up, bevel=.13)
    box((.9, .2, .55), mat(c.get("trim", c["color"]), .85), (0, -1.05, 2.95), parent=up, bevel=.08)
    for s in (-1, 1):
        box((.2, .05, 1.3), m, (s * .62, .53, 3.35), parent=up, bevel=.02)
        box((.2, 1.1, .05), m, (s * .62, 0, 4.0), parent=up, bevel=.02)


def medal(a, c):
    up = a.socket["UpperTorso"]
    ring(.42, .025, mat(c.get("chain", "#C9A23A"), .3, .1, .3), (0, .2, 3.72), up, (1, .85, 1), (1.05, 0, 0))
    cone(.15, .15, .07, mat(c["color"], .3, c.get("glow", .4), .1), (0, .56, 3.32), (math.pi / 2, 0, 0), up, 24)


def tophat(a, c):
    h, m = a.socket["Head"], mat(c["color"], .5)
    cone(.95, .95, .08, m, (0, 0, 4.98), (.06, 0, 0), h, 40)
    cone(.58, .66, .95, m, (0, -.03, 5.45), (.06, 0, 0), h, 40)
    cone(.605, .615, .17, mat(c.get("trim", "#7B2335"), .6), (0, -.005, 5.1), (.06, 0, 0), h, 40)


def cap(a, c):
    h, m = a.socket["Head"], mat(c["color"], .8)
    dome(m, h, lambda d: 4.88, .1, .04)
    s = 1 if not c.get("back") else -1
    cone(.52, .52, .06, mat(c.get("trim", c["color"]), .8), (0, s * .55, 4.9), (-s * .12, 0, 0), h, 30, scale=(1, .95, 1))
    ball(.05, mat(c.get("trim", c["color"]), .8), (0, 0, 5.24), h, n=10)


def beanie(a, c):
    """`ears`: "cat" or "bear"; `patch`: a sewn-on label color."""
    h, m, t = a.socket["Head"], mat(c["color"], .95), mat(c.get("trim", c["color"]), .95)
    dome(m, h, lambda d: 4.8, .13, .1)
    ring(.69, .1, t, (0, 0, 4.87), h, (1, 1, 1.45))
    for i in range(40):  # knitted ribs
        q = i * math.tau / 40
        ball(.045, t, (.775 * math.cos(q), .775 * math.sin(q), 4.87), h, (.55, 1.1, 2.7), (0, 0, q), 8)
    kind = c.get("ears")
    for s in (-1, 1):
        if kind == "bear":
            ball(.21, m, (s * .47, 0, 5.24), h, (1, .5, 1))
            ball(.13, t, (s * .48, .07, 5.25), h, (1, .5, 1))
        elif kind == "cat":
            cone(.27, .03, .46, m, (s * .44, 0, 5.32), (0, s * .32, 0), h, 4, scale=(1, .55, 1))
            cone(.16, .02, .3, t, (s * .445, .1, 5.29), (0, s * .32, 0), h, 4, scale=(1, .4, 1))
    if c.get("patch"):
        q = math.radians(62)
        box((.03, .24, .15), mat(c["patch"], .8), (.8 * math.cos(q), .8 * math.sin(q), 4.88), (0, 0, q), h, .012)
    if c.get("pom", not kind):
        ball(.17, t, (0, 0, 5.4), h)


def santahat(a, c):
    """Red hat with a flopped-over tip."""
    h, m, w = a.socket["Head"], mat(c.get("color", "#D2303A"), .85), mat("#FBF8F2", .95)
    dome(m, h, lambda d: 4.82, .12, .12)
    cone(.6, .36, .42, m, (.05, -.05, 5.3), (.1, .16, 0), h, 20)
    cone(.37, .15, .5, m, (.3, -.1, 5.56), (.1, 1.0, 0), h, 16)
    ball(.17, w, (.62, -.13, 5.6), h, n=14)
    ring(.7, .13, w, (0, 0, 4.88), h, (1, 1, 1.15))


def crown(a, c):
    h, m = a.socket["Head"], mat(c["color"], .3, .12, .3)
    N, v, f = 10, [], []
    for i in range(N * 2):
        t = i * math.pi / N
        r = .64
        v += [(r * math.cos(t), r * math.sin(t), 4.98), (r * 1.08 * math.cos(t), r * 1.08 * math.sin(t), 5.48 if i % 2 == 0 else 5.2)]
    for i in range(N * 2):
        j = (i + 1) % (N * 2)
        f.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    me = bpy.data.meshes.new("crown")
    me.from_pydata(v, [], f)
    add("crown", me, m, parent=h, smooth=False).modifiers.new("s", "SOLIDIFY").thickness = .06
    for i in range(N):
        t = i * math.tau / N
        ball(.06, mat(c.get("trim", "#D42A2A"), .2, .4), (.69 * math.cos(t), .69 * math.sin(t), 5.12), h, n=10)


def straw(a, c):
    h, m = a.socket["Head"], mat(c["color"], .9)
    cone(1.15, 1.08, .07, m, (0, 0, 4.98), (.05, 0, 0), h, 40)
    cone(.66, .5, .45, m, (0, 0, 5.2), (.05, 0, 0), h, 40)
    cone(.67, .65, .13, mat(c.get("trim", "#B5532E"), .8), (0, 0, 5.06), (.05, 0, 0), h, 40)


def wizard(a, c):
    h, m = a.socket["Head"], mat(c["color"], .85)
    cone(1.1, 1.05, .07, m, (0, 0, 4.96), (.05, 0, 0), h, 40)
    cone(.66, .34, .75, m, (0, 0, 5.32), parent=h, n=32)
    cone(.36, .03, .7, m, (0, -.13, 5.94), (.35, 0, 0), h, 32)
    cone(.675, .65, .14, mat(c.get("trim", "#E8B93A"), .5, .1), (0, 0, 5.05), parent=h, n=32)


def horns(a, c):
    for s in (-1, 1):
        tube(((s * .36, .22, 5.0), (s * .72, .3, 5.3), (s * .52, .34, 5.72)), (.13, .01), 1, mat(c["color"], .5), a.socket["Head"])


def headband(a, c):
    h, m = a.socket["Head"], mat(c["color"], .8)
    cone(.635, .635, .17, m, (0, 0, 4.86), parent=h, n=40)
    d = a.dangle(h, (.1, -.64, 4.86), 6)
    for x in (-.06, .08):
        box((.13, .03, .55), m, (x, 0, 0), (0, x, 0), d, .01, (0, 0, -.26))


def goggles(a, c):
    h, m = a.socket["Head"], mat(c["color"], .5)
    z = EYES if c.get("on") else 4.98
    cone(.67, .67, .12, mat(c.get("strap", "#3A2E28"), .8), (0, 0, z), parent=h, n=40)
    for s in (-1, 1):
        p = (-s * .275, .61, z)
        cone(.19, .17, .16, m, p, (-math.pi / 2, 0, -s * .38), h, 28)
        cone(.145, .145, .17, mat(c.get("lens", "#8FE0FF"), .1, .25), (p[0] * 1.02, .635, z), (-math.pi / 2, 0, -s * .38), h, 28)


EYES = 4.39


def glasses(a, c):
    h, m = a.socket["Head"], mat(c["color"], .4)
    for s in (-1, 1):
        ring(.17, .022, m, (s * .275, .625, EYES), h, (1.12, 1.05, 1), (math.pi / 2, 0, -s * .3))
        box((.03, .6, .04), m, (s * .56, .3, EYES), (0, 0, s * .12), h, .01)
    box((.14, .03, .03), m, (0, .67, EYES), parent=h, bevel=.01)


def eyepatch(a, c):
    h, m = a.socket["Head"], mat(c.get("color", "#1A1416"), .8)
    ball(.2, m, (-.275, .565, EYES), h, (1, .32, 1.05), (0, 0, .42))
    ring(.625, .02, m, (0, 0, 4.72), h, rot=(0, .33, 0))


def moustache(a, c):
    for s in (-1, 1):
        d = c.get("drop", 0)
        tube(((s * .0, .62, 4.27 - d), (s * .14, .64, 4.28 - d), (s * .29, .56, 4.17 - d + .13 * c.get("curl", 0))), (.075, .012), .8, mat(c["color"], .85), a.socket["Head"], (0, .2, 1))


def beard(a, c):
    """One solid low-poly beard along the jaw. `length`; `low`: how far under the mouth it starts (.16 leaves the mouth free)."""
    m, h = mat(c["color"], .9), a.socket["Head"]
    n, low, long, v, f = 16, c.get("low", 0), c.get("length", .35), [], []
    for i in range(n + 1):
        t = i / n * 2 - 1
        g = 90 + 84 * t
        top = 4.2 - low * (1 - abs(t) ** 2) + .42 * t ** 4
        tip = top - .1 - long * (1 - .6 * abs(t)) * (1 if i % 2 else .62)
        p, q = at(g, max(4.02, top), -.05), at(g, max(4.02, top), .05)
        for x, y, z in ((p.x, p.y, top), (q.x, q.y, top - .05), (q.x * .97, q.y * .97, (top + tip) / 2), (q.x * .8, q.y * .84, tip), (p.x * .72, p.y * .74, tip + .08)):
            v.append((x, y, z))
    for i in range(n):
        f += [(i * 5 + j, i * 5 + (j + 1) % 5, (i + 1) * 5 + (j + 1) % 5, (i + 1) * 5 + j) for j in range(5)]
    f += [(4, 3, 2, 1, 0), tuple(n * 5 + j for j in range(5))]
    me = bpy.data.meshes.new("beard")
    me.from_pydata(v, [], f)
    me.validate()
    add("beard", me, m, parent=h, smooth=False)


def ears(a, c):
    """Pointed animal ears."""
    for s in (-1, 1):
        cone(.2, .01, .45, mat(c["color"], .85), (s * .36, 0, 5.2), (0, s * .3, 0), a.socket["Head"], 4)
        cone(.12, .01, .3, mat(c.get("trim", "#F2A7BE"), .85), (s * .355, .08, 5.18), (0, s * .3, 0), a.socket["Head"], 4)


def bandana(a, c):
    """Cloth pulled up over the mouth, with a point on the chest. The mouth cannot be seen: talk with the eyes and body."""
    h, m = a.socket["Head"], mat(c["color"], .9)
    A, rows, v, f = 72, 9, [], []
    for i in range(A):
        q = i * math.tau / A
        g = max(0, math.sin(q))
        top, low = 4.24 + .05 * g, 4.0 - .4 * g ** 6
        for j in range(rows):
            k = j / (rows - 1)
            z = top + (low - top) * k
            fold = .028 * math.sin(k * 11 + 2.2 * abs(math.cos(q)) + (.8 if math.cos(q) > 0 else 0))
            r = .655 + fold + .09 * k * (1 - .4 * g)
            v.append((r * math.cos(q), r * math.sin(q) * 1.02, z))
    for i in range(A):
        for j in range(rows - 1):
            f.append((i * rows + j, (i + 1) % A * rows + j, (i + 1) % A * rows + j + 1, i * rows + j + 1))
    me = bpy.data.meshes.new("bandana")
    me.from_pydata(v, [], f)
    add("bandana", me, m, parent=h).modifiers.new("s", "SOLIDIFY").thickness = -.03
    if c.get("trim"):
        ring(.675, .018, mat(c["trim"], .9), (0, .01, 4.2), h, (1, 1.02, 1.6), (.04, 0, 0))
    ball(.1, m, (0, -.72, 4.14), h)
    d = a.dangle(h, (0, -.76, 4.12), 6)
    for s in (-1, 1):
        tube(((0, 0, 0), (s * .16, -.1, -.1), (s * .22, -.04, -.46)), (.11, .02), .35, m, d, (1, 0, 0))


def headphones(a, c):
    h, m, t = a.socket["Head"], mat(c["color"], .5), mat(c.get("trim", "#2A2730"), .8)
    v, f, N, K = [], [], 24, 8
    big = 1 if a.spec["hair"][0] not in ("bald", "mohawk") else 0  # the band goes over puffy hair
    for i in range(N + 1):
        q = math.pi * i / N
        for j in range(K):
            p = j * math.tau / K
            r = .84 + .035 * math.cos(p)
            v.append((r * math.cos(q) * (1 + big * .27 * math.sin(q)), .09 * math.sin(p), 4.6 + (r + .02) * math.sin(q) * (.98 + .13 * big)))
    f = [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for i in range(N) for j in range(K)]
    me = bpy.data.meshes.new("band")
    me.from_pydata(v, [], f)
    add("band", me, m, parent=h)
    for s in (-1, 1):
        for r, x, w, k in ((.25, .74, .14, t), (.235, .85, .13, m), (.13, .92, .03, t)):
            cone(r, r * .94, w, k, (s * (x + .07 * big), 0, 4.5), (0, s * math.pi / 2, 0), h, 28)


def clips(a, c):
    """Hair clips: `at` = [[angle, height, shape], ...]; 90 is the front. Shapes: bar, star, ball, heart."""
    m = mat(c["color"], .35, .15)
    for deg, z, *kind in c.get("at", [[128, 4.86, "bar"], [131, 4.76, "bar"]]):
        q = math.radians(deg)
        way = Vector((math.cos(q), math.sin(q), .25 if z > 4.8 else 0)).normalized()
        start = Vector((0, 0, z)) + way * 2
        hits = [r for t in getattr(a, "scalp", []) for r in [t.ray_cast(start, -way)] if r[0]]
        p, n = min(((r[0], r[1]) for r in hits), key=lambda r: (r[0] - start).length, default=(Vector((0, 0, z)) + way * .7, way))
        n = way if n.dot(way) < .3 else (n + way).normalized()
        o = empty(p + n * .02, a.socket["Head"])
        o.rotation_euler = n.to_track_quat("Y", "Z").to_euler()
        kind = kind[0] if kind else "bar"
        if kind == "bar":
            box((.2, .04, .05), m, (0, 0, 0), (0, -.35 if deg > 90 else .35, 0), o, .018)
        elif kind == "ball":
            ball(.07, m, (0, .02, 0), o)
        else:
            pts = ([((.12 if i % 2 == 0 else .055) * math.sin(i * math.pi / 5), (.12 if i % 2 == 0 else .055) * math.cos(i * math.pi / 5)) for i in range(10)] if kind == "star" else
                   [(.0065 * 16 * math.sin(i * math.tau / 24) ** 3, .0065 * (13 * math.cos(i * math.tau / 24) - 5 * math.cos(i * math.tau / 12) - 2 * math.cos(i * math.tau / 8) - math.cos(i * math.tau / 6))) for i in range(24)])
            me = bpy.data.meshes.new("clip")
            me.from_pydata([(0, .05, 0)] + [(x, .02, y) for x, y in pts] + [(x, -.03, y) for x, y in pts], [],
                           [(0, i + 1, (i + 1) % len(pts) + 1) for i in range(len(pts))]
                           + [(i + 1, (i + 1) % len(pts) + 1, (i + 1) % len(pts) + 1 + len(pts), i + 1 + len(pts)) for i in range(len(pts))])
            add("clip", me, m, parent=o, smooth=False)


def beads(points, r, m, parent, gap=.085, links=False):
    """A chain along a path of points."""
    p, out = [Vector(q) for q in points], []
    for i in range(61):
        t = i / 60
        out.append(p[0] * (1 - t) ** 3 + p[1] * 3 * t * (1 - t) ** 2 + p[2] * 3 * t * t * (1 - t) + p[3] * t ** 3)
    run, k = 0, 0
    for a, b in zip(out, out[1:]):
        run += (b - a).length
        if run >= gap * k:
            k += 1
            if links:
                o = ring(r, r * .32, m, a, parent, (1.45, 1, 1))
                o.rotation_euler = (b - a).to_track_quat("X", "Y" if k % 2 else "Z").to_euler()
            else:
                ball(r, m, a, parent, n=10)


def chain(a, c):
    """Necklace with a pendant: star, moon, cross or drop."""
    m, up = mat(c["color"], .25, .08, .5), a.socket["UpperTorso"]
    low = c.get("drop", 3.66)
    for s in (-1, 1):
        beads(((s * .5, .42, 4.02), (s * .46, .6, 3.8), (s * .24, .56, low + .06), (0, .56, low)), .036, m, up, .08, True)
    kind, z = c.get("pendant", "star"), low - .13
    if kind == "cross":
        box((.06, .05, .26), m, (0, .57, z - .03), parent=up, bevel=.012)
        box((.18, .05, .06), m, (0, .57, z + .02), parent=up, bevel=.012)
    elif kind == "drop":
        ball(.1, mat(c.get("gem", "#7FE8FF"), .1, .5), (0, .58, z), up, (.8, .5, 1.2))
    else:
        n = 4 if kind == "star" else 5
        pts = [((.15 if i % 2 == 0 else .05) * math.sin(i * math.pi / n), (.15 if i % 2 == 0 else .05) * math.cos(i * math.pi / n)) for i in range(2 * n)]
        me = bpy.data.meshes.new("pendant")
        me.from_pydata([(0, .62, z)] + [(x, .57, z + y) for x, y in pts], [], [(0, i + 1, (i + 1) % len(pts) + 1) for i in range(len(pts))])
        add("pendant", me, m, parent=up, smooth=False)


def hipchain(a, c):
    """Chain looping from the front of the belt to the side."""
    s, m = c.get("side", 1), mat(c["color"], .25, .08, .5)
    beads(((s * .42, .57, 2.26), (s * .5, .66, 1.75), (s * 1.12, .62, 1.62), (s * 1.09, .05, 2.24)), .05, m, a.socket["LowerTorso"], .105)
    if c.get("double"):
        beads(((s * .3, .57, 2.26), (s * .45, .7, 1.45), (s * 1.2, .7, 1.4), (s * 1.09, -.1, 2.24)), .036, m, a.socket["LowerTorso"], .09, True)


def cargo(a, c):
    """Pockets on the outside of the thighs."""
    m, t = mat(c["color"], .85), mat(c.get("trim", "#C9C4CF"), .3, .05, .4)
    for side, s in (("Right", 1), ("Left", -1)):
        b, up = a.box[side + "UpperLeg"], a.socket[side + "UpperLeg"]
        x = b[1] if s > 0 else b[0]
        box((.12, .62, .5), m, (x + s * .05, .02, 1.42), parent=up, bevel=.03)
        box((.15, .66, .16), m, (x + s * .055, .02, 1.63), parent=up, bevel=.03)
        ball(.035, t, (x + s * .135, .02, 1.6), up, n=10)


def baggy(a, c):
    """Wide trouser ends that bunch up over the shoes."""
    m = mat(c["color"], .85)
    for side in ("Right", "Left"):
        b, up = a.box[side + "LowerLeg"], a.socket[side + "LowerLeg"]
        x, w, d = (b[0] + b[1]) / 2, b[1] - b[0], b[3] - b[2]
        for z, tall, g, lean in ((.84, .6, .05, .015), (.42, .34, .12, -.035)):
            box((w + g, d + g * 1.6, tall), m, (x, 0, z), (lean, lean * .6, 0), up, .06)


def warmers(a, c):
    """Slouchy leg warmers."""
    m, t = mat(c["color"], .95), mat(c.get("trim", c["color"]), .95)
    for side in ("Right", "Left"):
        b, up = a.box[side + "LowerLeg"], a.socket[side + "LowerLeg"]
        x, w, d = (b[0] + b[1]) / 2, b[1] - b[0], b[3] - b[2]
        for i, (z, g) in enumerate(((.98, .05), (.8, .1), (.62, .14), (.43, .18))):
            box((w + g, d + g * 1.5, .21), t if i == 0 else m, (x, 0, z), (.03 * (-1) ** i, .03 * (-1) ** i, 0), up, .07)


def hem(a, c):
    """The gathered bottom edge of an oversized top, with matching sleeve ends."""
    m = mat(c["color"], .9)
    box((2.14, 1.14, .5), m, (0, 0, 2.22), parent=a.socket["LowerTorso"], bevel=.09)
    box((2.08, 1.08, .13), mat(c.get("trim", c["color"]), .9), (0, 0, 1.94), parent=a.socket["LowerTorso"], bevel=.03)
    for side in ("Right", "Left"):
        b = a.box[side + "LowerArm"]
        x, w, d, up = (b[0] + b[1]) / 2, b[1] - b[0], b[3] - b[2], a.socket[side + "LowerArm"]
        box((w + .1, d + .1, .34), m, (x, 0, 2.62), parent=up, bevel=.07)
        box((w + .05, d + .05, .12), mat(c.get("trim", c["color"]), .9), (x, 0, 2.41), parent=up, bevel=.03)


def sneakers(a, c):
    """Chunky trainers: `color` upper, `trim` panels, `sole`; `lost`: "Left" or "Right" for the one that is missing."""
    m, t, k = mat(c["color"], .6), mat(c.get("trim", "#FFFFFF"), .6), mat(c.get("sole", "#F4F1EA"), .7)
    for side in ("Right", "Left"):
        if side == c.get("lost"):
            continue
        b, up = a.box[side + "Foot"], a.socket[side + "Foot"]
        x, w = (b[0] + b[1]) / 2, b[1] - b[0]
        box((w + .1, 1.3, .13), k, (x, .09, .065), parent=up, bevel=.045)
        box((w + .05, 1.2, .24), m, (x, .07, .21), parent=up, bevel=.09)
        box((w + .07, .34, .16), t, (x, .56, .18), parent=up, bevel=.07)
        box((w + .07, .22, .2), t, (x, -.42, .23), parent=up, bevel=.05)
        for i in range(3):
            box((w * .5, .05, .035), k, (x, .16 + .11 * i, .335 - .012 * i), parent=up, bevel=.012)


HATS = ("santahat", "tophat", "cap", "beanie", "straw", "wizard", "foil")
PIECES = {f.__name__: f for f in (hood, collar, lapels, buttons, jacket, cuffs, santahat, boots, shoes, skirt, belt, apron, straps, scarf, cape, tie, bow,
                                  pads, plate, backpack, medal, tophat, cap, beanie, crown, straw, wizard, horns, headband, goggles, glasses,
                                  eyepatch, moustache, beard, ears, bandana, headphones, clips, chain, hipchain, cargo, baggy, warmers, hem, sneakers)}
PIECES.update(HELD)
