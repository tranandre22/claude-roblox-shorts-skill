"""Blender side: checks a shot for mistakes a viewer notices at once. Runs before every render and with make.py --hands. Each one came from the user's notes.

  ARMS    a hand lies in front of the body with a straight elbow (people.stiff)
  MOUTH   a mouth moves outside that person's own quoted words
  SPEAKER the one who is speaking is out of the picture, or turned away, or somebody else covers them or looks bigger
  CAMERA  on the way from one framing to the next, somebody who belongs to neither fills the picture
  CRASH   something that drives goes through a building, tree or lamp
  STRING  the string of a beard cuts through the hat, hair or head
"""
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from people import FPS, stiff


def mesh_tree(objects, dg):
    v, f = [], []
    for o in objects:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        n = len(v)
        v += [e.matrix_world @ x.co for x in me.vertices]
        f += [[n + k for k in p.vertices] for p in me.polygons]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(v, f) if f else None


def there(a, u):
    c = a.cfg
    return c.get("appear", 0) <= u <= c.get("vanish", 2)


def runs(frames, least):
    """First frame of every unbroken run of at least `least` frames."""
    out, start, last = [], None, None
    for f in [*frames, 10 ** 9]:
        if last is None or f != last + 1:
            if start is not None and last - start + 1 >= least:
                out.append(start)
            start = f
        last = f
    return out


def arms(a):
    if a.item or a.perched():  # held.py looks after hands that hold something
        return []
    return ["ARMS {}: straight elbow across the body from frame {}".format(a.name, f) for f in runs([i for i, p in enumerate(a.track) if stiff(p) is not None], 8)[:1]]


def mouth(a):
    own = a.cfg.get("words", [])
    wrong = [i for i, p in enumerate(a.track) if p["talk"] > .45 and "sneeze" not in str(a.cfg.get("act")) + str(a.cfg.get("then_act")) and not any(x[0] - .04 <= i / FPS <= x[1] + .04 for x in own)]
    return ["MOUTH {}: moves without speaking, frame {}".format(a.name, wrong[0])] if wrong else []


def spot(cam, p):
    """Where a point is in the picture: across and up (0-1), and how far away. Uses the camera as posed, without a scene update."""
    q = cam.o.matrix_basis.inverted() @ p
    far, d = -q.z, cam.o.data
    high = 36 / d.lens * max(.01, far)
    return q.x / (high * 9 / 16) + .5, q.y / high + .5 - d.shift_y, far


def camera(cam, actors, dur, frames):
    """Somebody who is in neither the framing before a move nor the one after it, but shows up large on the way."""
    def size(who, i):
        """Share of the picture's height a person takes up; 0 when out of it."""
        i = min(frames - 1, i)
        t, u = i / FPS, i / max(1, frames - 1)
        cam.pose(t, u)
        at, z = who.place(u), who.height(t)
        best = 0
        for up in (.8, 1.35):
            x, y, far = spot(cam, Vector((at.x, at.y, z + up * who.size)))
            if far > .1 and 0 < x < 1 and 0 < y < 1 and there(who, u):
                best = max(best, 1.75 * who.size * cam.o.data.lens / 36 / far)
        return best

    out = []
    for a, b, long in zip(cam.stops, cam.stops[1:], cam.moves[1:]):
        first, last = int(b.start * FPS), int((b.start + long) * FPS) + 1
        for who in actors.values():
            if who in (a.who, b.who) or size(who, first) or size(who, last):
                continue
            big = max(((size(who, i), i) for i in range(first, min(frames, last))), default=(0, 0))
            if big[0] > .45:
                out.append("CAMERA shows {} on the way, frame {}: move them, or go another way".format(who.name, big[1]))
    return out


def speaker(cam, actors, frames):
    out, sc = [], bpy.context.scene
    for a in actors.values():
        lost, seen = [], 0
        for i in frames:
            if not any(x[0] <= i / FPS <= x[1] for x in a.cfg.get("words", [])):
                continue
            if any(s.start <= i / FPS < s.start + long for s, long in zip(cam.stops[1:], cam.moves[1:])):
                continue  # on the way
            seen += 1
            sc.frame_set(i)
            dg = bpy.context.evaluated_depsgraph_get()
            cam.pose(i / FPS, i / max(1, (sc.frame_end or 1)))
            eye = cam.o.matrix_world.translation
            face = a.eyes() - Vector((0, 0, .1 * a.size))
            x, y, far = spot(cam, face)
            why = None if .04 < x < .96 and .3 < y < 1 else "is out of the picture"
            for b in actors.values():
                if b is a or not there(b, i / max(1, frames[-1])):
                    continue
                bx, by, near = spot(cam, b.eyes())
                if not why and 0 < bx < 1 and 0 < by < 1 and b.size / near > 1.25 * a.size / far:
                    why = "looks smaller than " + b.name
            ray = face - eye
            look = a.socket["Head"].matrix_world.to_3x3() @ Vector((0, 1, 0))
            if not why and look.angle(-ray) > math.radians(58):
                why = "is turned away from the camera"
            hit, at, _, _, o, _ = sc.ray_cast(dg, eye, ray.normalized(), distance=ray.length - .3)
            if not why and hit and o.original not in a.root.children_recursive and ray.length > 1:
                why = "is covered by " + o.name
            if why:
                lost.append((i, why))
        if seen and len(lost) > seen / 3:
            out.append("SPEAKER {} {} at frame {}".format(a.name, lost[0][1], lost[0][0]))
    return out


def crash(movers, scenery, frames):
    out, sc = [], bpy.context.scene
    for name, objects in movers:
        for i in frames:
            sc.frame_set(i)
            dg = bpy.context.evaluated_depsgraph_get()
            parts = [o for o in objects if o.type == "MESH" and not o.hide_render and max(o.dimensions) > .5]
            pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
            low, high = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
            close = []
            for o in scenery:
                box = [o.matrix_world @ Vector(c) for c in o.bound_box]
                if max(p.z for p in box) > .5 and all(min(p[k] for p in box) < high[k] and max(p[k] for p in box) > low[k] for k in range(3)):
                    close.append(o)
            if close and mesh_tree(parts, dg).overlap(mesh_tree(close, dg)):
                out.append("CRASH the {} drives through a {} at frame {}".format(name, close[0].name, i))
                break
    return out


def strings(actors, frames):
    out, sc = [], bpy.context.scene
    for a in actors.values():
        lines = [o for o in a.root.children_recursive if o.get("string")]
        if not lines:
            continue
        rest = [o for o in a.socket["Head"].children_recursive if o.type == "MESH" and not o.get("string") and not o.get("beard") and not o.hide_render and o.name.split(".")[0] != "face"] + [a.mesh["Head"]]
        for i in frames[::3]:
            sc.frame_set(i)
            dg = bpy.context.evaluated_depsgraph_get()
            if mesh_tree(lines, dg).overlap(mesh_tree(rest, dg)):
                out.append("STRING {}: the beard string cuts through the hat or head at frame {}".format(a.name, i))
                break
    return out


def check(shot, actors, frames, cam, movers, scenery):
    frames = list(frames)
    found = []
    for a in actors.values():
        found += arms(a) + mouth(a)
    found += speaker(cam, actors, frames) + crash(movers, scenery, frames[::2] + frames[-1:]) + strings(actors, frames) + camera(cam, actors, shot["frames"] / FPS, shot["frames"])
    return ["WATCH BAD shot {}: {}".format(shot["id"], x) for x in found]
