"""Blender side: simple low-poly hair. A style is one or two hollow shells that stand well off the head, with a cut zigzag edge, plus
a few spikes. No strands, no texture: shape, one flat color and soft baked shade do the work.

Places on the head are (angle, down):
  angle  degrees around the head: 90 = face, 270 = back, 0 = the character's right ear, 180 = the left ear
  down   0 = top of the head, .4 = where the sides begin (z 4.75), 1 = chin (z 3.9), 1.5 = mid chest
Eyes fill angles 45-81 and 99-135, from down .57 to .75; brows sit at about .5.

Every library/hair/build_<name>.py is a style too: a sculpted model, also there as a ready .blend file.
"""
import functools
import glob
import importlib
import math
import os
import random
import sys

from mathutils import Vector
from mathutils.bvhtree import BVHTree

import bpy

from shapes import add, mat, ring, rgb

TOP, SIDE, R = 5.2, 4.75, .635


def spot(deg, down, out):
    if down < .4:
        q = max(0, down) / .4 * math.pi / 2
        r, z = (R + out) * math.sin(q) ** .9, SIDE + (TOP - SIDE + out * 1.5) * math.cos(q)
    else:
        r, z = R + out, SIDE - (down - .4) / .6 * .85
    a = math.radians(deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def bend(points, t):
    """Catmull-Rom through the points."""
    n = len(points) - 1
    i = min(n - 1, int(t * n))
    k = t * n - i
    p = [points[min(n, max(0, i + j))] for j in (-1, 0, 1, 2)]
    return [.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k * k + (3 * b - a - 3 * c + d) * k ** 3) for a, b, c, d in zip(*p)]


class Wig:
    def __init__(self, actor, opts):
        self.a, self.r = actor, random.Random(opts.get("seed", actor.seed))
        self.hat, self.vol = opts.get("hat"), opts.get("volume", 1)
        color = actor.spec["hair"][1]
        base = [min(x, .58) for x in rgb(color)[:3]]
        k = 1 + .9 * max(0, 1 - max(base) / .12)  # dark hair is painted lighter, or its shapes cannot be seen
        self.color = [x * k + .006 for x in base]
        self.streak = rgb(opts["streak"])[:3] if opts.get("streak") else self.color
        self.tip = rgb(opts["tip"])[:3] if opts.get("tip") else None
        self.tie = mat(actor.spec["hair"][2] if len(actor.spec["hair"]) > 2 and actor.spec["hair"][2] else "#D42A2A", .5)
        self.clear()

    def clear(self):
        self.v, self.f, self.paint, self.shade, self.end = [], [], [], [], []  # end = how close to the tip, for dipped tips

    def point(self, p, shade=1, end=0):
        self.v.append(Vector(p))
        self.shade.append(shade)
        self.end.append(end)
        return len(self.v) - 1

    def face(self, ids, color):
        ids = [k for i, k in enumerate(ids) if k != ids[i - 1]]
        if len(ids) > 2:
            self.f.append(tuple(ids))
            self.paint.append(color)

    def teeth(self, a0, a1, n, tip, gap, wobble=.06):
        """A run of n points for the edge of a shell, between two angles: gap, tip, gap, tip ... gap."""
        w, out = (a1 - a0) / n, []
        for i in range(n):
            out += [(a0 + w * (i + (self.r.uniform(-.12, .12) if i else 0)), gap + (self.r.uniform(-.5, .5) * wobble if i else 0)),
                    (a0 + w * (i + self.r.uniform(.35, .75)), tip + self.r.uniform(-1, 1) * wobble)]
        return out + [(a1, gap)]

    def shell(self, edge, start=0, lift=.12, bulge=.05, flare=.06, tuck=.05, soft=0, streaks=(), pivot=None):
        """A hollow piece of hair from height `start` to a cut edge. edge = gap, tip, gap, tip ... (angle, down).
        lift: distance off the head; bulge: how round each tooth is; flare: tips turn out; tuck: gaps sink in; soft: rounded teeth."""
        closed = abs(edge[-1][0] - edge[0][0] - 360) < .01
        if self.hat:
            start = max(start, .24)
            edge = [(x, max(d, .43)) for x, d in edge]  # a parting may not climb into the hat
        cols = []
        for i, ((a, d), (b, e)) in enumerate(zip(edge, edge[1:])):
            for k in ((0, .5) if not soft else (0, .33, .67)):
                s = k + soft * ((1 - math.cos(math.pi * k)) / 2 - k)
                cols.append((a + (b - a) * k, d + (e - d) * s, k if i % 2 == 0 else 1 - k, i // 2))
        if not closed:
            cols.append((*edge[-1], 0, len(edge) // 2 - 1))
        rows, sides = (0, .2, .4, .58, .74, .88, 1), []
        for inner in (0, 1):
            grid = []
            for a, d, tooth, _ in cols:
                line = []
                for t in rows:
                    h = start + (d - start) * t
                    grow = lift * self.vol * (min(1, .72 + h) if h < .5 else max(.55, 1.15 - .3 * h))
                    out = grow + bulge * self.vol * math.sin(math.pi * min(1, t * .8)) * (tooth - .3) + (flare * tooth - tuck * (1 - tooth)) * t ** 2.5
                    if self.hat:
                        out = min(out, .02 + .5 * max(0, h - .42))
                    p = spot(a, h, out - .065 * inner * (1 - t ** 3))
                    line.append(self.point(p - Vector(pivot or (0, 0, 0)), .6 if inner else 1, t))
                grid.append(line)
            sides.append(grid)
        n = len(cols)
        for inner, grid in enumerate(sides):
            for i in range(n if closed else n - 1):
                x, y, color = grid[i], grid[(i + 1) % n], self.streak if cols[i][3] in streaks else self.color
                for j in range(len(rows) - 1):
                    q = [x[j], x[j + 1], y[j + 1], y[j]]
                    a, b, c, d = (self.v[k] for k in (sides[0][i][j], sides[0][i][j + 1], sides[0][(i + 1) % n][j + 1], sides[0][(i + 1) % n][j]))
                    if (b + d).xy.length > (a + c).xy.length:  # fold outwards; both layers alike, or the inner one pokes through
                        q = q[1:] + q[:1]
                    for tri in (q[:3], [q[0], *q[2:]]):
                        self.face(tri[::-1] if inner else tri, color)
        for i in range(n if closed else n - 1):  # close the cut edge
            a, b = sides
            j = (i + 1) % n
            self.face([a[i][-1], b[i][-1], b[j][-1], a[j][-1]], self.color)

    def spike(self, path, width, thick=.5, streak=False, free=False, full=.0, n=4, pivot=None):
        """A pointed low-poly lock. path = (angle, down, out) places, or plain points if free. full = where it is widest."""
        if self.hat and not free and path[0][1] < .5:
            return
        P = [Vector(bend(path, i / n)) if free else spot(*bend([(a, d, o * self.vol) for a, d, o in path], i / n)) for i in range(n + 1)]
        P = [p - Vector(pivot or (0, 0, 0)) for p in P]
        rings = []
        for i, p in enumerate(P[:-1]):
            t = i / n
            d = (P[i + 1] - P[max(0, i - 1)]).normalized()
            out = Vector((p.x, p.y, max(0, p.z - SIDE))) if not free else Vector((p.x * .5, p.y - .05, .05))
            side = d.cross(out)
            side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
            up = side.cross(d).normalized()
            w = width * (.55 + .45 * t / full if t < full else 1 - ((t - full) / (1 - full)) ** 1.05)
            rings.append([self.point(p + side * x * w + up * y * w * thick, 1 if y >= 0 else .7, t) for x, y in ((-1, 0), (-.4, .85), (.5, .8), (1, 0), (0, -.7))])
        tip, color = self.point(P[-1], 1, 1), self.streak if streak else self.color
        for a, b in zip(rings, rings[1:]):
            for j in range(5):
                k = (j + 1) % 5
                self.face([a[j], a[k], b[k], b[j]], color)
        for j in range(5):
            self.face([rings[-1][j], rings[-1][(j + 1) % 5], tip], color)
        self.face(rings[0][::-1], color)

    def puff(self, p, r, streak=False, squash=.85):
        """A low-poly ball, for buns and curls."""
        turn, rows = self.r.uniform(0, 2), []
        for i in range(1, 5):
            q = math.pi * i / 5
            rows.append([self.point(Vector(p) + Vector((math.sin(q) * math.cos(a), math.sin(q) * math.sin(a), math.cos(q) * squash)) * r * self.r.uniform(.94, 1.06), 1, .5)
                         for a in (turn + j * math.tau / 8 + i * .39 for j in range(8))])
        top, low = self.point(Vector(p) + Vector((0, 0, r * squash)), 1, .5), self.point(Vector(p) - Vector((0, 0, r * squash)), .7, .5)
        color = self.streak if streak else self.color
        for j in range(8):
            k = (j + 1) % 8
            self.face([top, rows[0][j], rows[0][k]], color)
            self.face([low, rows[-1][k], rows[-1][j]], color)
            for a, b in zip(rows, rows[1:]):
                self.face([a[j], b[j], b[k], a[k]], color)

    def sprout(self, a=80, high=.34, lean=.3, width=.07):
        """The loose tuft standing up on top."""
        if not self.hat:
            x, y, z = math.cos(math.radians(a)), math.sin(math.radians(a)), TOP + .2 * self.vol
            self.spike([(0, 0, z - .08), (x * lean * .3, y * lean * .3, z + high * .7), (x * lean, y * lean, z + high), (x * lean * 2, y * lean * 2, z + high * .7)], width, .6, free=True, full=.35, n=5)

    def tail(self, at, points, widths, parent, speed=7, tie=True):
        """A swinging tail: a few fat locks from one tie. points are offsets from the tie."""
        self.build(parent)
        d = self.a.dangle(parent, at, speed)
        if tie:
            ring(.1, .045, self.tie, (0, 0, 0), d, rot=Vector((0, 0, 1)).rotation_difference(Vector(points[1])).to_euler())
        for i, w in enumerate(widths):
            q = Vector((self.r.uniform(-1, 1), self.r.uniform(-1, 1), 0)).normalized() * (.1 * (i > 0))
            self.spike([Vector(p) + q * min(1.5, j * .8) + Vector((0, 0, .16 * i * (j == len(points) - 1))) for j, p in enumerate(points)], w, .7, i == 1, free=True, full=.45, n=6)
        self.build(d)

    def build(self, parent):
        if not self.v:
            return
        if parent == self.a.socket["Head"]:
            self.a.scalp = getattr(self.a, "scalp", []) + [BVHTree.FromPolygons(self.v, self.f)]  # so clips can sit on the hair
        me = bpy.data.meshes.new("hair")
        me.from_pydata(self.v, [], self.f)
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        me.set_sharp_from_angle(angle=math.radians(48))  # soft surfaces, crisp cut edges
        self.bake(me)
        rows = []
        for f, color in zip(self.f, self.paint):
            for i in f:
                c = color
                if self.tip:
                    k = min(1, max(0, (self.end[i] - .45) / .45))
                    c = [a + (b - a) * k for a, b in zip(color, self.tip)]
                rows += [min(1, x * self.shade[i]) for x in c] + [1]
        me.color_attributes.new("hair", "FLOAT_COLOR", "CORNER").data.foreach_set("color", rows)
        m = bpy.data.materials.get("hair")
        if not m:
            m = bpy.data.materials.new("hair")
            m.use_nodes = True
            n = m.node_tree.nodes
            a = n.new("ShaderNodeVertexColor")
            a.layer_name = "hair"
            m.node_tree.links.new(a.outputs[0], n["Principled BSDF"].inputs["Base Color"])
            n["Principled BSDF"].inputs["Roughness"].default_value, n["Principled BSDF"].inputs["Specular IOR Level"].default_value = .75, .2
        add("hair", me, m, parent=parent, smooth=False).visible_shadow = False  # keeps the face bright and the eyes readable
        self.clear()

    def bake(self, me):
        """Soft shade where hair lies under other hair, and a gentle fade from the lit top to the tips."""
        tree, far, rays = BVHTree.FromPolygons(self.v, self.f), .5, []
        for i in range(14):
            z = 1 - (i + .5) / 14 * .92
            q, r = i * 2.39996, math.sqrt(1 - z * z)
            rays.append((r * math.cos(q), r * math.sin(q), z))
        top, low = max(p.z for p in self.v), min(p.z for p in self.v)
        for i, v in enumerate(self.v):
            n = me.vertices[i].normal
            a = n.orthogonal().normalized()
            b, start, dark = n.cross(a), v + n * .02, 0
            for x, y, z in rays:
                hit = tree.ray_cast(start, a * x + b * y + n * z, far)[3]
                dark += 0 if hit is None else 1 - hit / far
            self.shade[i] *= (1 - .75 * min(1, dark / 14 * 1.5)) * (.84 + .24 * (v.z - low) / max(.3, top - low))


# ---------- styles ----------
# fringes: the edge of the hair over the face, from the left temple side (angle 40) to the other (140); gap, tip, gap ...
CHOPPY = [(40, .5), (47, .74), (54, .42), (64, .53), (72, .36), (87, .58), (97, .38), (110, .52), (121, .4), (134, .72), (140, .5)]
NEAT = [(40, .5), (45, .72), (51, .45), (62, .53), (75, .46), (90, .55), (105, .46), (118, .53), (129, .45), (135, .72), (140, .5)]


def rest(w, n, tip, gap, wobble=.06):
    """The edge from one temple round the back to the other."""
    return w.teeth(140, 400, n, tip, gap, wobble)[1:]


def flicks(w, spots):
    """Spikes that break the outline: (angle, down, turn, drop, out, width)."""
    for a, d, turn, drop, out, width in spots:
        top = .02 + .5 * max(0, d - .42) if w.hat else .19  # where the shell's surface is: the root hides under it
        w.spike([(a - turn * .5, d - drop * .4, top - .19), (a + turn * .3, d + drop * .35, top + out * .25), (a + turn, d + drop, top + out * .75)], width * 1.25, .6, full=.35, n=5)


def messy(w, h):
    w.shell(w.teeth(138, 402, 8, 1.04, .84), .3, .05, .05, .05)
    w.shell(CHOPPY + rest(w, 8, .84, .6, .08), 0, .22, .08, .1, .06)
    flicks(w, [(172, .34, 12, .14, .3, .13), (8, .36, -12, .12, .32, .13), (150, .14, 22, .08, .26, .12), (30, .12, -24, .1, .24, .12), (204, .56, 10, .16, .24, .12), (-22, .58, -12, .14, .24, .12)])
    w.sprout(35, .26, .22)


def fluffy(w, h):
    """A rounded cloud with soft scallops."""
    w.shell(w.teeth(138, 402, 7, 1.0, .84, .04), .3, .08, .08, .0, .06, 1)
    w.shell([(40, .5), (48, .7), (55, .44), (67, .55), (79, .42), (92, .57), (104, .42), (115, .54), (126, .43), (134, .7), (140, .5)] + rest(w, 7, .82, .62, .05), 0, .27, .13, .03, .09, 1, (3,))
    w.sprout(150, .2, .2, .08)


def short(w, h):
    w.shell([(40, .44), (46, .58), (53, .4), (64, .5), (74, .4), (88, .51), (100, .4), (112, .49), (124, .4), (134, .58), (140, .44)] + rest(w, 9, .78, .64, .04), 0, .16, .06, .06, .05)
    flicks(w, [(160, .22, 14, .1, .16, .11), (20, .22, -14, .1, .16, .11)])
    w.sprout(60, .15, .35, .07)


def swept(w, h):
    """Everything combed over to one side, one eye half hidden."""
    w.shell(w.teeth(138, 402, 8, 1.02, .84), .3, .05, .05, .05)
    w.shell([(40, .5), (47, .7), (54, .36), (61, .44), (68, .32), (84, .5), (90, .42), (106, .62), (112, .52), (128, .84), (140, .56)] + rest(w, 7, .84, .62), 0, .22, .08, .09, .06, 0, (3,))
    flicks(w, [(66, .1, 40, .26, .12, .17), (172, .4, 12, .16, .26, .13), (6, .4, -12, .14, .24, .12)])


def curtain(w, h):
    """Middle part, two big wings framing the face."""
    w.shell(w.teeth(138, 402, 8, 1.06, .88), .3, .05, .05, .05)
    w.shell([(40, .6), (45, .94), (51, .62), (57, .66), (74, .34), (80, .42), (90, .13), (100, .42), (106, .34), (123, .66), (129, .62), (135, .94), (140, .6)] + rest(w, 7, .86, .64), 0, .23, .09, .07, .04, 0, (1, 4))
    flicks(w, [(176, .5, 10, .16, .22, .12), (4, .5, -10, .16, .22, .12)])


def back(w, h, length, n, wobble=.1):
    """Long hair down the back as one piece, on a pivot so it sways."""
    w.build(h)
    at = (0, -.45, 4.5)
    d = w.a.dangle(h, at, 6)
    w.shell(w.teeth(196, 344, n, length, length - .22, wobble), .36, .1, .04, .1, .03, pivot=at)
    w.build(d)


def wolf(w, h):
    """Short on top, long at the neck, every layer flicking out."""
    back(w, h, 1.6, 6)
    w.shell(w.teeth(138, 402, 8, 1.12, .84), .3, .05, .05, .09)
    w.shell([(40, .55), (46, .9), (53, .52), (62, .6), (72, .34), (83, .5), (92, .24), (102, .5), (110, .36), (121, .6), (128, .52), (135, .9), (140, .55)] + rest(w, 7, .72, .52), 0, .22, .08, .13, .05, 0, (0, 5))
    flicks(w, [(176, .62, 12, .06, .34, .12), (4, .62, -12, .06, .34, .12), (184, .8, 10, .1, .28, .11), (-4, .8, -10, .1, .28, .11), (160, .2, 18, .1, .22, .13), (20, .2, -18, .1, .22, .13)])
    w.sprout(20, .16, .4)


def bob(w, h):
    w.shell([(40, .8), (44, 1.0), (50, .5), (62, .54), (75, .49), (90, .56), (105, .49), (118, .54), (130, .5), (136, 1.0), (140, .8)] + rest(w, 8, 1.04, .94, .03), 0, .21, .09, -.03, .04)


def long(w, h):
    back(w, h, 2.0, 5, .08)
    w.shell(NEAT + rest(w, 7, .9, .66), 0, .21, .08, .05, .05)
    for s in (-1, 1):  # two long locks in front of the ears
        w.spike([(90 + s * 50, .3, .08), (90 + s * 56, .7, .13), (90 + s * 54, 1.12, .08), (90 + s * 48, 1.36, .05)], .17, .45, full=.4, n=5)


def tied(w):
    """Shared start of the tied-up styles: hair pulled back, soft fringe, a lock at each ear."""
    w.shell(NEAT + rest(w, 6, .82, .72, .03), 0, .15, .06, .0, .03)
    for s in (-1, 1):
        w.spike([(90 + s * 52, .34, .05), (90 + s * 57, .7, .09), (90 + s * 50, 1.12, .05)], .12, .45, full=.35)


def ponytail(w, h):
    tied(w)
    if not w.hat:
        w.tail((0, -.68, 5.02), [(0, .05, 0), (0, -.36, .2), (.02, -.6, -.4), (.06, -.4, -1.3)], (.3, .22, .2), h)


def pigtails(w, h):
    tied(w)
    for s in (-1, 1):
        w.tail((s * .72, -.12, 4.78), [(-s * .06, 0, .02), (s * .26, 0, .14), (s * .44, 0, -.36), (s * .24, .04, -1.15)], (.26, .19), h, 8)


def bun(w, h):
    tied(w)
    if not w.hat:
        w.puff((0, -.22, 5.64), .32)
        w.build(h)
        ring(.21, .05, w.tie, (0, -.19, 5.38), h, rot=(.25, 0, 0))


def curly(w, h):
    """A cloud of low-poly puffs."""
    w.shell([(40, .5), (90, .36), (140, .5)] + rest(w, 5, .84, .8, .02), 0, .08, 0, 0, 0)
    for i in range(46):
        d = .03 + .84 * ((i + .5) / 46) ** .8
        a = (i * 137.508) % 360
        if d > .38 and 42 < a < 138 or w.hat and d < .5:
            continue
        w.puff(spot(a, d, .1 * w.vol), w.r.uniform(.17, .24), i % 7 == 3)


def mohawk(w, h):
    w.shell([(40, .4), (60, .42), (90, .38), (120, .42), (140, .4)] + rest(w, 6, .74, .68, .02), 0, .03, 0, 0, 0)
    if not w.hat:
        for i in range(7):
            q = math.radians(38 + 21 * i)
            p, d = Vector((0, .5 * math.cos(q), 4.74 + .42 * math.sin(q))), Vector((0, math.cos(q), math.sin(q)))
            w.spike([p, p + d * .34 + Vector((0, -.03, 0)), p + d * .66 + Vector((0, -.18, .03))], .2, .9, i % 2 == 1, free=True, full=.25)


def bald(w, h):
    pass


MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "hair")


def sculpted(w, h, name):
    """A finished model from library/hair/, in this character's colors. `streak` colors its darker clumps, `tip` the ends."""
    if MODELS not in sys.path:
        sys.path.append(MODELS)
    m = importlib.import_module("clumps").pieces(importlib.import_module("build_" + name))
    for hang in sorted(set(m.hangs), key=str):  # the fixed part, then each part that sways by itself
        home, seen = Vector(hang or (0, 0, 0)), {}
        for f, k in zip(m.f, m.piece):
            if m.hangs[k] != hang or w.hat and max(m.v[i].z for i in f) > 5.35:  # buns and tufts have no room under a hat
                continue
            if w.hat and min(m.shade[i] for i in f) < .56 * m.tones[k] and max((under_hat(m.v[i]) - m.v[i]).length for i in f) > .004:
                continue  # the dark underside of a clump that the hat presses flat would show through it as patches
            for i in f:
                if i not in seen:
                    seen[i] = w.point((under_hat(m.v[i]) if w.hat else m.v[i]) - home, m.shade[i], m.end[i])
            w.face([seen[i] for i in f], w.streak if m.tones[k] < .97 else w.color)
        at = w.a.dangle(h, hang, 6) if hang else h
        if hang:
            at["calm"] = .3 if hang[1] > 0 else .5  # tresses on the chest stay close to it
        w.build(at)


def under_hat(p):
    """Press a point down so that a hat fits over it. Layers get thinner but keep their order, or they would flicker through each other."""
    far = math.hypot(p.x, p.y)
    if p.z > SIDE:
        k = math.hypot(far / (R + .03), (p.z - SIDE) / (TOP + .02 - SIDE))
        s = (1 + (k - 1) * .12) / k if k > 1 else 1
        return Vector((p.x * s, p.y * s, SIDE + (p.z - SIDE) * s))
    room = R + .03 + .7 * (SIDE - p.z)  # must meet the part above without a jump, or the layers cut through each other at the brim
    s = (room + (far - room) * (.12 + min(.88, 4 * (SIDE - p.z)))) / far if far > room else 1
    return Vector((p.x * s, p.y * s, p.z))


STYLES = {f.__name__: f for f in (messy, fluffy, short, swept, curtain, wolf, bob, long, ponytail, pigtails, bun, curly, mohawk, bald)}
for path in glob.glob(os.path.join(MODELS, "build_*.py")):
    name = os.path.basename(path)[6:-3]
    STYLES[name] = functools.partial(sculpted, name=name)


def hair(actor, hat=False):
    """spec["hair"] = [style, color, tie color, {"streak", "tip", "seed", "volume"}]"""
    style, *rest = actor.spec["hair"]
    if style not in STYLES:
        raise SystemExit("Unknown hair style: {}. Use: {}".format(style, ", ".join(STYLES)))
    w, h = Wig(actor, {**(rest[2] if len(rest) > 2 else {}), "hat": hat}), actor.socket["Head"]
    STYLES[style](w, h)
    w.build(h)
