"""Blender side: the drawn face: plain ink on skin. Solid black eyes with one white dot, a hairline brow, a tiny mouth; no eye color.
The feeling comes from the lid line, the brow and the mouth alone. Every expression is a row of numbers in library/faces/faces.json,
drawn with one fixed set of points, so any face can melt into any other, blink, and flap its mouth.

Face space: x = distance around the head (+ = viewer's right), z = height above the eye line, in rig units (head is 1.2).
In an eye, u runs from the inner corner (-1) to the outer corner (1).
"""
import math
import os

import bpy

from shapes import add, mat, rgb

R, EYE_Z = .6, 4.39
EYE_X, MOUTH_Z = .28, -.3
N = 17
T = [2 * i / (N - 1) - 1 for i in range(N)]
# a wedge: steep at the nose, highest at the outer corner, where the lower edge climbs up to meet it
TOP = ((-1, -.1), (-.88, .62), (-.6, .86), (0, .98), (.5, 1), (.8, .98), (1, .9))
LOW = ((-1, -.1), (-.86, -.72), (-.55, -.98), (0, -1), (.4, -.9), (.72, -.3), (1, .9))
BOX = [(math.copysign(abs(math.cos(a)) ** .72, math.cos(a)), math.copysign(abs(math.sin(a)) ** .72, math.sin(a))) for a in (math.pi * (1 - i / (N - 1)) for i in range(N))]  # half of a rounded square


def radius(z):
    """The rig's head: a cylinder with rounded ends."""
    d = max(0, 4.2 - z, z - 4.8)
    return .3 + math.sqrt(max(0, .09 - d * d))


def wrap(x, z, layer):
    z += EYE_Z
    r, a = radius(z) + .005 + .0026 * layer, x / R
    return (-r * math.sin(a), r * math.cos(a), z)


def lerp(a, b, k):
    return a + (b - a) * k


def smooth(k):
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def along(knots, u):
    """A smooth curve through knots."""
    i = max(1, next((j for j, k in enumerate(knots) if k[0] >= u), len(knots) - 1))
    (x0, a), (x1, b) = knots[i - 1], knots[i]
    p, q = knots[max(0, i - 2)], knots[min(len(knots) - 1, i + 1)]
    k, d = (u - x0) / (x1 - x0), x1 - x0
    m0, m1 = (b - p[1]) / (x1 - p[0]) * d, (q[1] - a) / (q[0] - x0) * d
    return a * (1 + 2 * k) * (1 - k) ** 2 + m0 * k * (1 - k) ** 2 + b * k * k * (3 - 2 * k) + m1 * k * k * (k - 1)


class Sheet:
    """Collects strokes and fills as one mesh with a material per color."""
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def strip(self, top, bottom, layer, color, rows=4):
        k, n = len(self.v), rows + 1  # rows let tall fills follow the rounded chin
        self.v += [wrap(lerp(a[0], b[0], j / rows), lerp(a[1], b[1], j / rows), layer) for a, b in zip(top, bottom) for j in range(n)]
        for i in range(len(top) - 1):
            for j in range(rows):
                q = k + n * i + j
                self.f.append((q, q + 1, q + n + 1, q + n))
                self.m.append(color)

    def pen(self, pts, widths, layer, color):
        """An ink line whose width changes along the way."""
        up, dn, n = [], [], len(pts)
        for i, p in enumerate(pts):
            a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            size, k = math.hypot(dx, dz) or 1, widths[i] / 2
            up.append((p[0] - dz / size * k, p[1] + dx / size * k))
            dn.append((p[0] + dz / size * k, p[1] - dx / size * k))
        self.strip(up, dn, layer, color, 1)

    def stroke(self, pts, width, layer, color, taper=.6):
        n = len(pts)
        self.pen(pts, [width * (1 - taper + taper * math.sin(math.pi * i / (n - 1))) for i in range(n)], layer, color)

    def disc(self, x, z, w, h, layer, color, outline=None):
        pts = outline or [(math.cos(i * math.tau / 20), math.sin(i * math.tau / 20)) for i in range(20)]
        k = len(self.v)
        self.v += [wrap(x, z, layer)] + [wrap(x + a * w, z + b * h, layer) for a, b in pts]
        for i in range(len(pts)):
            self.f.append((k, k + 1 + i, k + 1 + (i + 1) % len(pts)))
            self.m.append(color)


STAR = [((1 if i % 2 == 0 else .45) * math.sin(i * math.pi / 5), (1 if i % 2 == 0 else .45) * math.cos(i * math.pi / 5)) for i in range(10)]


def eye(sh, s, p, look):
    size, opened, tilt = p.get("size", 1), p.get("open", 1), p.get("tilt", 0)
    even = p.get("even", 0)  # 1 = every character gets the same round gag eye
    cx = s * (EYE_X + p.get("apart", 0))
    w, h = lerp(look["w"], .14, even) * size ** .7, lerp(look["h"], .165, even) * size
    rnd, slant = lerp(max(look["round"], p.get("round", 0)), 1, even), look["slant"] * (1 - even)
    lid = p.get("lid", 0) + look["lid"] * (1 - even) * (1 - p.get("wide", 0))
    line = p.get("line", 0)  # 1 = the same thick line all round

    def lids(u):
        ball = math.sqrt(max(0, 1 - abs(u) ** 2.3))
        hi, lo = lerp(along(TOP, u), ball, rnd), lerp(along(LOW, u), -ball, rnd)
        hi = min(hi, 1 - 2 * lid + u * tilt + .05 * (1 - u * u))
        lo = max(lo, -1 + 2 * p.get("low", 0) - .12 * u * u)
        shut = -.3 + p.get("arc", -.4) * (1 - u * u)
        hi = max(hi, lo)
        return h * (lerp(shut, hi, opened) + u * slant), h * (lerp(shut, lo, opened) + u * slant)

    X = lambda u: cx + s * w * u
    edge = [lids(u) for u in T]
    top, bottom = [(X(u), e[0]) for u, e in zip(T, edge)], [(X(u), e[1]) for u, e in zip(T, edge)]
    sh.strip(top, bottom, 1, "white")
    gx, gz = p.get("gaze", [0, 0])
    big = p.get("iris", 1)
    r = look["iris"] * w * big * 1.12 if not even else .094 * big * size ** .5
    ix, iz = cx + gx - s * .27 * w * (1 - even) * (1 if big >= .9 else .3), gz + p.get("drop", 0) * h
    rz = lerp(h * (1.25 if big >= .9 else big * 1.1), r * p.get("tall", 1.22), even)  # a full-size iris runs from lid to lid
    a, b = [], []
    for x, z in BOX:
        q = min(cx + w, max(cx - w, ix + r * x))
        hi, lo = lids((q - cx) * s / w)
        u, v = min(iz + rz * z, hi), max(iz - rz * z, lo)
        if u < v:
            u = v = min(max(iz, lo), hi)
        a.append((q, u))
        b.append((q, v))
    sh.strip(a, b, 3, "ink")
    g = p.get("shine", 1) * (1 if opened > .5 else 0)
    u = (ix - cx) * s / w
    hi, lo = min(lids(u)[0], iz + rz), max(lids(u)[1], iz - rz)
    dot = min(.021, (hi - lo) * .16) * g
    sh.disc(ix + s * .1 * r, lerp(lo, hi, .68), dot * 1.05, dot * 1.25, 8, "shine")  # the one white dot
    q = p.get("star", 0) * opened
    sh.disc(ix, iz, .085 * q, .092 * q, 8, "shine", STAR)
    q = p.get("spiral", 0) * opened
    sh.stroke([(cx + .1 * q * (i / 40) * math.cos(i * .42), .125 * q * (i / 40) * math.sin(i * .42)) for i in range(41)], .016 * q, 4, "ink", .2)
    # the lid: thin at the nose, thick outside, ending in a pointed wing; nothing underneath
    wing = look["wing"] * (1 - even) * (1 - line)
    ox, oz = top[-1]
    up = .35 if opened > .5 else -.15
    pts = top + [(ox + s * .055 * wing * j / 4, oz + .055 * up * wing * j / 4) for j in (1, 2, 3, 4)]
    fat = [lerp(.012 + .022 * smooth((u + 1.05) / 1.7), .024, line) for u in T]
    sh.pen(pts, fat + [fat[-1] * (1 - j / 4) for j in (1, 2, 3, 4)], 9, "ink")
    sh.pen(bottom, [lerp(.009 * smooth((u - .3) / .3), .024, line) * (opened if line < .5 else 1) for u in T], 9, "ink")
    n = look["lash"] * (1 - even)
    for i in range(2):
        u = .92 - .26 * i
        z, q = lids(u)[0], (.058 - .012 * i) * n
        sh.pen([(X(u), z), (X(u) + s * q * .7, z + q * .4), (X(u) + s * q * 1.05, z + q * (.85 + .15 * i))], [.022 * n, .013 * n, 0], 9, "ink")
    for i in range(3):
        u = .74 - .24 * i
        z, q = lids(u)[1], .03 * n * opened
        sh.pen([(X(u), z), (X(u) + s * q * .4, z - q * .5), (X(u) + s * q * .6, z - q)], [.009 * n, .006 * n, 0], 9, "ink")
    sh.stroke([(X(u * .6), lids(u * .6)[1] - .03) for u in T], .007 * p.get("bags", 0), 9, "ink", .9)
    # brow: a hairline
    bz, bt, long = h * (1 - lid) + .075 + p.get("brow", 0), p.get("brow_tilt", 0), .135 * p.get("brow_len", 1)
    sh.stroke([(cx + s * (long * u - .01), bz + long * u * bt * .75 + p.get("brow_curve", .012) * (1 - u * u)) for u in T], .0125 * p.get("brow_fat", 1), 9, "pen", .75)
    # tears: a drop gathering at the outer corner, and a stream
    n = p.get("pool", 0) * opened
    px, pz = X(.5), lids(.5)[1] + .006
    for color, layer, grow in (("ink", 10, .012), ("tear", 11, 0)):
        sh.disc(px, pz, (.056 + grow) * n, (.044 + grow) * n, layer, color)
        sh.disc(px + s * .022 * n, pz - .05 * n, (.034 + grow) * n, (.036 + grow) * n, layer, color)
    sh.disc(px - .014 * n, pz + .012 * n, .016 * n, .012 * n, 12, "shine")
    n = p.get("tears", 0) * opened
    x, z = X(.1), lids(.1)[1]
    sh.strip([(x - .02 * n, z), (x - .026 * n, z - .1 * n), (x - .03 * n, z - .22 * n), (x - .016 * n, z - .28 * n)],
             [(x + .02 * n, z), (x + .026 * n, z - .1 * n), (x + .03 * n, z - .22 * n), (x + .016 * n, z - .28 * n)], 8, "tear")
    sh.disc(x + .006 * n, z - .19 * n, .007 * n, .035 * n, 9, "shine")
    b, bx, z = p.get("blush", 0), cx + s * .07, -.15
    sh.disc(bx, z, .098 * b, .04 * b, 0, "blush")
    sh.disc(bx, z, .06 * b, .024 * b, 1, "blush2")
    b = p.get("hatch", 0)
    for i in (-1, 0, 1):
        sh.stroke([(bx + .034 * i + .016 * j, z + .026 * j * b) for j in (-1, 0, 1)], .009 * b, 2, "pink", .5)


def mouth(sh, m):
    m = {k: v * 1.25 if k in ("w", "up", "down", "wave", "cat", "peak", "saw") else [c * 1.25 for c in v] if k == "curve" else v for k, v in m.items()}  # readable on a phone
    w, z0 = m.get("w", .06), MOUTH_Z + m.get("y", 0)
    a, b, c = m.get("curve", [0, 0, 0])
    up, down, wave = m.get("up", 0), m.get("down", 0), m.get("wave", 0)

    def base(t):
        return (z0 + b + (c - a) / 2 * t + ((a + c) / 2 - b) * t * t + wave * math.sin(t * 7.5)
                - m.get("cat", 0) * abs(math.sin(math.pi * t)) - m.get("peak", 0) * (abs(t) - .5))

    x = [m.get("x", 0) + w * t for t in T]
    hi = [base(t) + up * (1 - t * t) ** .5 for t in T]
    lo = [base(t) - down * (1 - abs(t) ** m.get("square", 2.4)) ** .7 for t in T]
    sh.strip(list(zip(x, hi)), list(zip(x, lo)), 1, "mouth")
    n = m.get("tongue", 0)
    sh.strip([(q, lerp(v, u, n * (1 - abs(t) ** 2) * .9)) for q, u, v, t in zip(x, hi, lo, T)], list(zip(x, lo)), 2, "tongue")
    n = m.get("teeth", 0)
    sh.strip(list(zip(x, hi)), [(q, lerp(u, v, n)) for q, u, v in zip(x, hi, lo)], 3, "teeth")
    n = m.get("saw", 0)  # a row of small points
    for i in (4, 8, 12):
        sh.strip([(x[i - 2], hi[i - 2]), (x[i], hi[i]), (x[i + 2], hi[i + 2])], [(x[i - 2], hi[i - 2]), (x[i], hi[i] - .026 * n), (x[i + 2], hi[i + 2])], 4, "teeth", 1)
    n = m.get("fang", 0)
    i = 12
    sh.strip([(x[i] - .02 * n, hi[i - 1]), (x[i], hi[i]), (x[i] + .02 * n, hi[i + 1])],
             [(x[i] - .018 * n, hi[i - 1] - .004 * n), (x[i], hi[i] - .055 * n), (x[i] + .018 * n, hi[i + 1] - .004 * n)], 4, "teeth", 1)
    thick = m.get("line", .0145)
    sh.stroke(list(zip(x, hi)), thick, 5, "pen", .55)
    sh.stroke(list(zip(x, lo)), thick, 5, "pen", .55)


def draw(p, look):
    sh = Sheet()
    for s in (-1, 1):
        eye(sh, s, {**p, **(p.get("one", {}) if s > 0 else {})}, look)
    mouth(sh, p.get("mouth", {}))
    n = p.get("nose", 0)  # scribbled blush across the nose
    sh.stroke([(.085 * t * (1 if n else 0), -.09 + .034 * n * (-1) ** i) for i, t in enumerate(T[2:15])], .017 * n, 2, "pink", .3)
    n = p.get("sweat", 0)
    sh.disc(.45, .12, .026 * n, .036 * n, 7, "tear")
    sh.stroke([(.45, .13), (.45, .17), (.45, .13 + .095 * n)], .034 * n, 7, "tear", .75)
    sh.disc(.443, .113, .007 * n, .012 * n, 8, "shine")
    n = p.get("vein", 0)
    for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        sh.stroke([(.47 + a * k * n, .2 + b * j * n) for k, j in ((.012, .052), (.019, .019), (.052, .012))], .015 * n, 12, "ink", .3)
    n = p.get("shade", 0)
    for i in range(9):  # dark lines falling over the brow
        x = -.4 + .1 * i
        sh.stroke([(x, .36), (x, .36 - .08 * n), (x, .36 - (.13 + .06 * (i % 2)) * n)], .013 * n, 0, "ink", .3)
    return sh


def wide(p, talk):
    """The same face with its mouth opened for speech."""
    m = dict(p.get("mouth", {}))
    m["down"] = m.get("down", 0) * .6 + .062 * talk
    m["up"] = m.get("up", 0) + .006
    m["w"], m["wave"], m["cat"], m["peak"] = max(.055, m.get("w", .06) * .95), 0, 0, 0
    m["tongue"], m["teeth"] = max(.45, m.get("tongue", 0)), min(.25, m.get("teeth", 0))
    return {**p, "mouth": m}


def shut(p):
    one = {k: v for k, v in p.get("one", {}).items() if k != "open"}
    return {**p, "open": 0, "one": one}


def mix(a, b, k):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#{:02X}{:02X}{:02X}".format(*(round(lerp(x, y, k)) for x, y in zip(a, b)))


class Face:
    """One mesh; each face is a shape key, with its own blink and speech keys on top."""
    def __init__(self, socket, spec, steps):
        """steps: [[numbers, when 0-1], ...]; the first is the starting face."""
        look = spec["look"]
        first = draw(steps[0][0], look)
        me = bpy.data.meshes.new("face")
        me.from_pydata(first.v, [], first.f)
        skin = spec["skin"]
        dark = max(rgb(skin)[:3]) < .03  # on a black-skinned monster, brows and mouth take the hair color
        paints = {"ink": mat("#050406", .95), "pen": mat(spec["hair"][1] if dark else "#050407", .95), "white": mat("#FFFFFF", .95, .35), "shine": mat("#FFFFFF", .4, 1), "tear": mat("#DDEFF8", .2, .5),
                  "blush": mat(mix(skin, "#F0607A", .16), .9), "blush2": mat(mix(skin, "#F0607A", .26), .9), "pink": mat(mix(skin, "#E8486C", .5), .9),
                  "mouth": mat("#5A2A33", .85), "teeth": mat("#FFFDF6", .5, .35), "tongue": mat("#D98A94", .8)}
        for k in ("ink", "pen"):
            paints[k].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0  # no sky on the ink: true black
        names = list(paints)
        for m in paints.values():
            me.materials.append(m)
        me.polygons.foreach_set("material_index", [names.index(m) for m in first.m])
        self.o = add("face", me, None, parent=socket, smooth=False)
        self.o.visible_shadow = False
        base = self.o.shape_key_add(name="start", from_mix=False)
        self.steps = []
        for i, (p, when) in enumerate(steps):
            key = base if i == 0 else self.key("face {}".format(i), draw(p, look), base)
            self.steps.append((when, key if i else None, self.key("blink {}".format(i), draw(shut(p), look), key),
                               self.key("talk {}".format(i), draw(wide(p, 1), look), key)))
        self.closed = [p.get("open", 1) == 0 for p, _ in steps]

    def key(self, name, sheet, base):
        k = self.o.shape_key_add(name=name, from_mix=False)
        k.data.foreach_set("co", [c for v in sheet.v for c in v])
        k.relative_key, k.slider_min, k.slider_max = base, -.5, 1.5
        return k

    def pose(self, t, dur, blink, talk):
        """Weights change over about 4 frames with a little overshoot, so a new face pops."""
        w = []
        for when, *_ in self.steps:
            q = (t - when * dur) / .14
            w.append(0 if q <= 0 else 1 if q > 3 else 1 - math.exp(-3.2 * q) * math.cos(4.2 * q))
        w[0] = 1
        for i, (_, face, shut_key, talk_key) in enumerate(self.steps):
            after = 1
            for j in range(i + 1, len(w)):
                after *= 1 - w[j]
            v = w[i] * after
            if face:
                face.value = v
            v = min(1, max(0, v))
            shut_key.value = 0 if self.closed[i] else v * blink
            talk_key.value = v * talk

    def keyframe(self, i, on=True):
        for _, *keys in self.steps:
            for k in keys:
                if k:
                    k.keyframe_insert("value", frame=i)


class Pictures:
    """Finished face images laid on the head like stickers, one shown at a time. Same use as Face."""
    WIDE, TALL, UP = 1.2, .9, .36  # the frame every image has, in head units; UP = part above the eye line

    def __init__(self, socket, spec, steps):
        base = [p["picture"][:-4].split("~")[0] for p, _ in steps]  # each face has its own blink and speech picture
        self.when = [w for _, w in steps]
        self.main = [self.sticker(socket, p["picture"]) for p, _ in steps]
        self.shut = [self.sticker(socket, b + "~blink.png") for b in base]
        self.said = [self.sticker(socket, b + "~talk.png") for b in base]
        self.now = self.main[0]
        self.show()

    def sticker(self, socket, path):
        nx, nz, v, uv = 40, 30, [], []
        for j in range(nz + 1):
            for i in range(nx + 1):
                a, b = i / nx, j / nz
                v.append(wrap((a - .5) * self.WIDE, self.UP - b * self.TALL, 1))
                uv.append((a, 1 - b))
        f = [(k, k + nx + 1, k + nx + 2, k + 1) for j in range(nz) for k in range(j * (nx + 1), j * (nx + 1) + nx)]
        me = bpy.data.meshes.new("face")
        me.from_pydata(v, [], f)
        me.uv_layers.new().data.foreach_set("uv", [c for q in f for i in q for c in uv[i]])
        o = add("face", me, self.paint(path), parent=socket)
        o.visible_shadow = False
        return o

    def paint(self, path):
        m = bpy.data.materials.get(path[-60:])
        if m:
            return m
        m = bpy.data.materials.new(path[-60:])
        m.use_nodes = True
        n, link = m.node_tree.nodes, m.node_tree.links.new
        b, t = n["Principled BSDF"], n.new("ShaderNodeTexImage")
        t.image, t.extension, t.interpolation = bpy.data.images.load(path), "CLIP", "Cubic"
        link(t.outputs["Color"], b.inputs["Base Color"])
        link(t.outputs["Color"], b.inputs["Emission Color"])
        link(t.outputs["Alpha"], b.inputs["Alpha"])
        b.inputs["Emission Strength"].default_value = .14  # whites and irises stay readable in the dark
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1, 0
        m.surface_render_method = "BLENDED"
        return m

    def show(self):
        for o in self.main + self.shut + self.said:
            o.hide_render = o.hide_viewport = o is not self.now

    def pose(self, t, dur, blink, talk):
        i = max(k for k, w in enumerate(self.when) if t >= w * dur or k == 0)
        self.now = (self.shut if blink > .5 else self.said if talk > .45 else self.main)[i]
        self.show()

    def keyframe(self, i, on=True):
        for o in self.main + self.shut + self.said:
            o.hide_render = o.hide_viewport = not on or o is not self.now
            o.keyframe_insert("hide_render", frame=i)
            o.keyframe_insert("hide_viewport", frame=i)
