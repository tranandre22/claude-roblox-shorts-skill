"""Shared tools for the library's sculpted hair: big clumps laid on a hair-shaped volume around the R15 head (1.2 wide, z 3.9 to 5.1, face = +Y).

A style is a small file next to this one with NAME, COLOR, SIZE, EDGE and draw(m, light). Places on the head are (angle, down, lift):
  angle  90 = face, 270 = back, 0 = character's right ear, 180 = left ear
  down   0 = crown, 1 = where the sides begin (z 4.65), 2 = chin
         long hair goes on: 2 = shoulders, 3 = mid chest, 4 = hips (z 2.5)
  lift   distance off the hair's surface; a rising lift at the end makes the tip flick out
Below the shoulders keep long hair in front (angle 36 to 144) or behind (216 to 324): in between are the shoulders and arms.
"""
import math

import bmesh
import bpy
from mathutils import Quaternion, Vector

R, H, ZC, WALL, POW = .735, .66, 4.65, .72, 2.25  # hair volume: radius, dome height, where the dome starts, length of the sides


LONG = None  # (half width, half depth) of the block that long hair falls around, or None for hair that ends at the chin


def size(r, h, long=None):
    global R, H, LONG
    R, H, LONG = r, h, long


def surf(deg, down):
    a = math.radians(deg)
    if down <= 1:
        q = max(down, 0) * math.pi / 2
        r, h = math.sin(q), math.cos(q)
        k = (r ** POW + h ** POW) ** (-1 / POW)
        return Vector((R * r * k * math.cos(a), R * r * k * math.sin(a), ZC + H * h * k))
    z = ZC - (down - 1) * WALL
    return Vector((wall(z, a) * math.cos(a), wall(z, a) * math.sin(a), z))


def wall(z, a):
    """Radius of the hair volume at a height below the dome, in the direction a (radians)."""
    if not LONG:
        return R - .07 * max(0, (ZC - z) / WALL) ** 2
    k = min(1, max(0, (4.5 - z) / .6))
    k = k * k * (3 - 2 * k)  # from round at the cheeks to a rounded block that clears chest and back
    return R * (1 - k) + k * ((abs(math.cos(a)) / LONG[0]) ** 4 + (abs(math.sin(a)) / LONG[1]) ** 4) ** -.25


def head(z):
    """Radius of the rig's head at a height."""
    steps = [(3.99, .513), (4.08, .578), (4.2, .601), (4.8, .601), (4.92, .578), (5.01, .513), (5.08, .416), (5.1, .3)]
    for (a, r), (b, q) in zip(steps, steps[1:]):
        if a <= z <= b:
            return r + (q - r) * (z - a) / (b - a)
    return .513 if z < 4 else .3


def snap(p):
    """Nearest place on the hair volume (close enough), and the direction out of it."""
    r = math.hypot(p.x, p.y) or 1e-6
    if p.z >= ZC:
        h = p.z - ZC
        k = ((r / R) ** POW + (h / H) ** POW) ** (-1 / POW)
        g, up = (r * k / R) ** (POW - 1) / R, (h * k / H) ** (POW - 1) / H
        return Vector((p.x * k, p.y * k, ZC + h * k)), Vector((p.x / r * g, p.y / r * g, up)).normalized()
    k = wall(p.z, math.atan2(p.y, p.x)) / r
    return Vector((p.x * k, p.y * k, p.z)), Vector((p.x / r, p.y / r, 0))


def spline(pts, t):
    n = len(pts) - 1
    i = min(n - 1, int(t * n))
    k = t * n - i
    a, b, c, d = (pts[min(n, max(0, i + j))] for j in (-1, 0, 1, 2))
    return .5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k * k + (3 * b - a - 3 * c + d) * k ** 3)


class Mesh:
    def __init__(self):
        self.v, self.f, self.shade, self.uv, self.sharp, self.piece, self.tones, self.hangs, self.now = [], [], [], [], set(), [], [1], [None], None  # piece = which clump a face is part of
        self.end = []  # how far each point is along its clump, 0 to 1, for tips in another color

    def start(self, tone):
        """Every clump calls this first."""
        self.tones.append(tone)
        self.hangs.append(self.now)

    def hang(self, pivot=None):
        """Clumps made from here on sway together around `pivot` when a character moves; None = fixed to the head."""
        self.now = pivot

    def point(self, p, shade, uv, end=0):
        self.v.append(p)
        self.end.append(end)
        self.shade.append(shade)
        self.uv.append(uv)
        return len(self.v) - 1

    def face(self, *ids):
        ids = [k for i, k in enumerate(ids) if k != ids[i - 1]]
        if len(ids) > 2:
            self.f.append(ids)
            self.piece.append(len(self.tones) - 1)


def lock(m, pts, w, ridge=.3, bulge=.3, root=.45, peak=.42, long=14, fine=True, blunt=0, tone=1, thin=False, full=1.6, fade=1, curl=None):
    """One clump. w = half width, ridge -1..1 = where the crease runs, root = share of the width at the start, peak = widest place,
    blunt = share of the width left at the end (0 = a point), tone = lighter or darker than the rest, thin = a loose wisp,
    full = how long it stays wide before the tip (1.6 = leaf, 4 = long tress), fade = how much of the style's TIP color its end takes (0 to 1),
    curl = (radius, degrees, lean, neck) rolls the end up after the last place: lean 0 turns away from the head, 90 along it to higher angles, -90 to lower ones;
    neck = share of the width where the roll begins (peak is then counted up to there, full is not used)."""
    m.start(tone)
    place = [surf(a, d) for a, d, _ in pts]
    lifts = [p[2] for p in pts]

    def centre(t):
        s, n = snap(spline(place, t))
        return s, n, spline(lifts, t)

    left = (-1, -.8, -.45, 0) if fine else (-1, -.55)
    right = (.5, 1) if fine else (1,)
    if ridge < 0:
        across = [-x for x in reversed(right)]
        across = [ridge + (ridge + 1) * x for x in across] + [ridge] + [ridge - (1 - ridge) * x for x in reversed(left)][1 if fine else 0:]
    else:
        across = [ridge + (ridge + 1) * x for x in left if x] + [ridge] + [ridge + (1 - ridge) * x for x in right]
    under = (.5, -.5) if fine else (0,)
    if thin:
        across, under = [-1, ridge, 1], (0,)
    rows, straight, part = [], long, 1
    if curl:
        radius, turn, lean = curl[0], math.radians(curl[1]), math.radians(curl[2])
        reach = sum((b - a).length for a, b in zip(place, place[1:]))
        part = reach / (reach + turn * radius * .85)  # share of the clump that lies on the head
        straight = long - max(4, round(long * min(.5, turn / 9)))
    for i in range(long + 1):
        if i > straight:  # carry the last frame on, in ever smaller circles
            u, step = (i - straight) / (long - straight), turn / (long - straight)
            if i == straight + 1:
                axis = tan.cross(out * math.cos(lean) + side * math.sin(lean)).normalized()
            tan.rotate(Quaternion(axis, step / 2))
            c = c + tan * step * radius * (1.3 - .9 * u)
            tan.rotate(Quaternion(axis, step / 2))
            side.rotate(Quaternion(axis, step))
            out.rotate(Quaternion(axis, step))
            t, bend = part + (1 - part) * u, (1 - free) * max(0, 1 - 3 * u)
        else:
            t = i / straight if curl else (i / long) ** .9
            s, n, up = centre(t)
            a, b = centre(max(0, t - .02)), centre(min(1, t + .02))
            tan = ((b[0] + b[1] * b[2]) - (a[0] + a[1] * a[2])).normalized()
            side = n.cross(tan).normalized()
            out = tan.cross(side).normalized()
            c, free, bend = s + n * up, min(1, max(0, up) / .22), None
            t *= part
        wide = root + (1 - root) * math.sin(min(1, t / peak) * math.pi / 2) if t < peak else (1 - ((t - peak) / (1 - peak)) ** full) ** 1.25
        wide = blunt + (1 - blunt) * max(0, wide) if t > peak else wide
        if curl:
            x = min(1, t / part)
            k = max(0, (x - peak) / (1 - peak))
            wide = root + (1 - root) * math.sin(x / peak * math.pi / 2) if x < peak else 1 - (1 - curl[3]) * k * k * (3 - 2 * k)
            wide = curl[3] * (1 - u ** 1.8) ** .9 if i > straight else wide
        half = w * wide
        shade = tone * (.62 + .38 * math.sin(math.pi * min(1, .12 + t * .8)))

        def at(v, high):
            flat = side * (v * half)
            if bend is not None:
                return c + flat + out * (high - bend * (v * half) ** 2 / (2 * R))
            wrap = snap(s + flat)[0] - s
            return c + wrap.lerp(flat, free) + out * high

        if i == long and not blunt:
            rows.append([m.point(c, shade * .9, (.5, 1), fade)] * (len(across) + len(under)))
            continue
        tall, dip = bulge * w * wide ** .8, t * fade
        row = []
        for v in across:
            k = (ridge - v) / (ridge + 1) if v < ridge else (v - ridge) / (1 - ridge)
            row.append(m.point(at(v, tall * (1 - k ** (2.2 if (v < ridge) == (ridge > 0) else 1.35))), shade * (.8 if abs(v) > .98 else 1), (v / 2 + .5, t), dip))
        for v in under:
            row.append(m.point(at(v, -.35 * tall), shade * .55, (v / 2 + .5, t), dip))
        rows.append(row)
    n, crease = len(rows[0]), min(range(len(across)), key=lambda k: abs(across[k] - ridge))
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for k in range(n):
            j = (k + 1) % n
            m.face(a[k], b[k], b[j], a[j])
        for k in (0, len(across) - 1) + ((crease,) if i > long * .3 else ()):
            m.sharp.add(frozenset((a[k], b[k])))
    m.face(*rows[0])
    if blunt:
        m.face(*rows[-1][::-1])


def cap(m, EDGE, around=48, down=9, inset=.03):
    """The under-layer. EDGE = its lower rim as (angle, down)."""
    def edge(a):
        for (a0, d0), (a1, d1) in zip(EDGE, EDGE[1:]):
            if a0 <= a <= a1:
                k = (a - a0) / (a1 - a0)
                return d0 + (d1 - d0) * (3 * k * k - 2 * k ** 3)
    rings, top = [], m.point(surf(0, 0) - Vector((0, 0, inset)), .72, (.5, 0))
    for i in range(1, down + 2):
        ring = []
        for k in range(around):
            a = 360 * k / around
            if i <= down:
                s = surf(a, edge(a) * i / down)
                p, shade = s - snap(s)[1] * inset, .72
            else:  # turn in to the head, so nobody can look up into the hair
                p, shade = surf(a, edge(a)), .3
                q = (head(p.z) - .015) / math.hypot(p.x, p.y)
                p = Vector((p.x * q, p.y * q, p.z + .01))
            ring.append(m.point(p, shade, (k / around, i / (down + 1))))
        rings.append(ring)
    for k in range(around):
        j = (k + 1) % around
        m.face(top, rings[0][k], rings[0][j])
        for a, b in zip(rings, rings[1:]):
            m.face(a[k], b[k], b[j], a[j])
        m.sharp.add(frozenset((rings[-2][k], rings[-2][j])))


def shave(m, EDGE, top=.5, off=.022, light=False, tone=.9):
    """Short hair that hugs the head, for an undercut. EDGE = its lower rim as (angle, down) with sharp corners: hairline, sideburns, ears, neck.
    Give it as the first clump. It counts as a darker clump, so `streak` can color it."""
    m.start(tone)
    n, off = (30, off + .014) if light else (72, off)  # flat faces cut the corner of a round head, so fewer of them stand further off
    turns = sorted({a % 360 for a, _ in EDGE} | {360 * k / n for k in range(n)})
    down, grid = 5 if light else 9, []
    for a in turns:
        d = next(d0 + (d1 - d0) * (a - a0) / (a1 - a0) for (a0, d0), (a1, d1) in zip(EDGE, EDGE[1:]) if a0 <= a <= a1)
        hi, lo, c = surf(a, top).z, surf(a, d).z, Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        hi = max(min(hi, 5.05), lo + .05)
        line = []
        for i in range(down + 1):
            z = hi + (lo - hi) * i / down
            line.append(m.point(c * (head(z) + off) + Vector((0, 0, z)), tone * (1 - .12 * i / down), (a / 360, i / down)))
        line.append(m.point(c * (head(lo) - .02) + Vector((0, 0, lo + .01)), tone * .6, (a / 360, 1)))
        grid.append(line)
    for x, y in zip(grid, grid[1:] + grid[:1]):
        for i in range(down + 1):
            m.face(x[i], x[i + 1], y[i + 1], y[i])
        m.sharp.add(frozenset((x[down], y[down])))


def strand(m, path, w, long=14, tone=1):
    """A thin curved spike through plain points."""
    m.start(tone)
    path, rows = [Vector(p) for p in path], []
    for i in range(long):
        t = i / long
        c, d = spline(path, t), (spline(path, min(1, t + .03)) - spline(path, max(0, t - .03))).normalized()
        side = d.cross(Vector((0, 1, .3))).normalized()
        up = side.cross(d)
        k = w * math.sin(math.pi * (.2 + .8 * t)) ** .8
        rows.append([m.point(c + side * x * k + up * y * k, tone * s, (x / 2 + .5, t)) for x, y, s in ((-1, 0, .85), (.2, .6, 1), (1, 0, .85), (0, -.4, .7))])
    end = m.point(path[-1], tone, (.5, 1))
    for a, b in zip(rows, rows[1:] + [[end] * 4]):
        for k in range(4):
            j = (k + 1) % 4
            m.face(a[k], b[k], b[j], a[j])
        m.sharp.update((frozenset((a[0], b[0])), frozenset((a[2], b[2]))))
    m.face(*rows[0])


def loop(m, base, along, across, length, breadth, w, thick=.035, long=22, tone=1, twist=0):
    """A ribbon of hair folded into a loop: leaves `base` in the direction `along`, turns in the plane of `across`, and comes back."""
    m.start(tone)
    along = along.normalized()
    across = (across - along * across.dot(along)).normalized()
    flat, rows = along.cross(across), []
    for i in range(long + 1):
        t = i / long
        q = math.tau * t
        x, y = length * (1 - math.cos(q)) / 2, breadth * math.sin(q) * math.sin(q / 2) ** .6
        dx, dy = length * math.sin(q) / 2, breadth * (math.cos(q) * math.sin(q / 2) ** .6 + .3 * math.sin(q) * math.cos(q / 2) * max(.05, math.sin(q / 2)) ** -.4)
        d = math.hypot(dx, dy) or 1
        out = (along * dy - across * dx) / d  # away from the hole
        out = -out if out.dot(along * (x - length * .55) + across * y) < 0 and .1 < t < .9 else out
        if t <= .1:
            out = across
        elif t >= .9:
            out = -across
        k = .34 + .66 * math.sin(math.pi * t) ** .7
        c = base + along * x + across * y + flat * twist * (t - .5)
        lit = tone * (.72 + .28 * math.sin(math.pi * t))
        row = [m.point(c + flat * w * k * v + out * thick * h, lit * s, (v / 2 + .5, t)) for v, h, s in
               ((-1, 0, .82), (-.55, .85, 1), (.1, 1.15, 1), (.6, .75, 1), (1, 0, .82), (0, -.45, .58))]
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(6):
            j = (k + 1) % 6
            m.face(a[k], b[k], b[j], a[j])
        for k in (0, 4):
            m.sharp.add(frozenset((a[k], b[k])))
    m.face(*rows[0])
    m.face(*rows[-1][::-1])


def pieces(style, light=False):
    """The style as plain points and faces, every face turned outwards."""
    size(*style.SIZE, getattr(style, "LONG", None))
    m = Mesh()
    inset = getattr(style, "INSET", .03)
    cap(m, style.EDGE, *((24, 5, inset + .025) if light else (48, 9, inset)))
    style.draw(m, light)
    me = bpy.data.meshes.new("tmp")
    me.from_pydata(m.v, [], m.f)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    m.f = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    return m


def material(name, color, tip=None):
    """`tip` = a second color that the ends of the clumps fade into."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    n, l = t.nodes, t.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    col, sh, mix = n.new("ShaderNodeRGB"), n.new("ShaderNodeVertexColor"), n.new("ShaderNodeMix")
    col.name = col.label = "HAIR COLOR"
    col.outputs[0].default_value = (*color, 1)
    sh.layer_name = "Shade"
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1
    ins = [x for x in mix.inputs if x.type == "RGBA"]
    if tip:
        dip, far, blend = n.new("ShaderNodeRGB"), n.new("ShaderNodeVertexColor"), n.new("ShaderNodeMix")
        dip.name = dip.label = "TIP COLOR"
        dip.outputs[0].default_value = (*tip, 1)
        far.layer_name, blend.data_type = "Tip", "RGBA"
        a, b2 = [x for x in blend.inputs if x.type == "RGBA"]
        l.new(far.outputs[0], blend.inputs[0])
        l.new(col.outputs[0], a)
        l.new(dip.outputs[0], b2)
        l.new(next(x for x in blend.outputs if x.type == "RGBA"), ins[0])
        dip.location, far.location, blend.location = (-900, 120), (-900, -80), (-460, 200)
    else:
        l.new(col.outputs[0], ins[0])
    l.new(sh.outputs[0], ins[1])
    l.new(next(x for x in mix.outputs if x.type == "RGBA"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    b.inputs["Specular IOR Level"].default_value = .4
    col.location, sh.location, mix.location = (-620, 260), (-620, 40), (-300, 200)
    mat.diffuse_color = (*[c ** .6 for c in color], 1)
    return mat


def build(style, light=False, mat=None):
    """One mesh object, not yet in a collection. light=True: the same shape under 4,000 triangles (Roblox's limit for one accessory)."""
    m, name = pieces(style, light), style.NAME + ("_Light" if light else "")
    me = bpy.data.meshes.new(name)
    me.from_pydata([v - Vector((0, 0, 4.5)) for v in m.v], [], m.f)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for e in me.edges:
        e.use_edge_sharp = frozenset(e.vertices) in m.sharp
    uv = me.uv_layers.new(name="UVMap")
    sh = me.color_attributes.new("Shade", "BYTE_COLOR", "CORNER")
    for c in me.loops:
        uv.data[c.index].uv = m.uv[c.vertex_index]
        k = m.shade[c.vertex_index]
        sh.data[c.index].color = (k, k, k, 1)
    if getattr(style, "TIP", None):
        far = me.color_attributes.new("Tip", "FLOAT_COLOR", "CORNER")
        for c in me.loops:
            k = min(1, max(0, (m.end[c.vertex_index] - .45) / .45))  # the same fade as scripts/hair.py
            far.data[c.index].color = (k, k, k, 1)
    me.materials.append(mat or material(style.NAME, style.COLOR, getattr(style, "TIP", None)))
    me.validate()
    ob = bpy.data.objects.new(name, me)
    ob.location = (0, 0, 4.5)  # origin = middle of the head
    return ob


def wear(ob, rig):
    """Fix the hair to the rig's Head bone without moving it."""
    ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", "Head"
    bpy.context.view_layer.update()
    b = rig.pose.bones["Head"]
    rest = rig.matrix_world @ b.bone.matrix_local
    rest.translation = rig.matrix_world @ b.bone.tail_local
    ob.matrix_parent_inverse = rest.inverted()


def save(style, path):
    """Write the reusable .blend: the full model, and the light one hidden."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = material(style.NAME, style.COLOR, getattr(style, "TIP", None))
    for light in (False, True):
        ob = build(style, light, mat)
        c = bpy.data.collections.new(ob.name)
        bpy.context.scene.collection.children.link(c)
        c.objects.link(ob)
        ob.asset_mark()
        ob.asset_data.description = "Hair for the R15 head. Color: material node HAIR COLOR"
        if light:
            ob.hide_render = True
            ob.hide_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=path)


def open_rig(path):
    """Open the rig. The project's own copy is a bare parts library, so its parts are put in the scene."""
    bpy.ops.wm.open_mainfile(filepath=path, use_scripts=False)
    rig = bpy.data.objects["Roblox_R15"]
    home = bpy.data.collections.new("R15")
    bpy.context.scene.collection.children.link(home)
    for o in [rig, *rig.children]:
        if not o.users_collection:
            home.objects.link(o)
        o.hide_render = False
        o.hide_set(False)
    if not home.objects:
        bpy.data.collections.remove(home)
    bpy.context.view_layer.update()
    return rig


def fit(style, rig_file, path):
    """Save a copy of the rig wearing the hair."""
    rig = open_rig(rig_file)
    ob = build(style)
    bpy.data.objects["Head"].users_collection[0].objects.link(ob)
    wear(ob, rig)
    bpy.ops.wm.save_as_mainfile(filepath=path)
