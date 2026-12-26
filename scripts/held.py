"""Blender side: checks that whatever a character holds is really held and can be seen. Runs before every render and with make.py --hands.

For each held item, on a few frames of the shot:
  clip    share of the item that is inside the arms or hands (should be about 0)
  gap     metres from the item to the nearest hand (more than a few cm = floating)
  seen    share of the item's camera side that is not covered by the one holding it (or by anyone, when the camera is on them),
          while it is in the picture
  cut     share that sticks out at the left or right edge of the picture
  text    share of a small item that lies under the captions
cut and text count only when two of the frames have them, so a passing camera move is fine.
"""
import random

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils.bvhtree import BVHTree

ARM = ("LowerArm", "Hand", "UpperArm")
CLIP, GAP, SEEN, CUT, TEXT = .06, .05, .6, .3, .4
BIG = ("box", "bucket", "baby", "mower", "cow", "wheel", "toaster", "sack")  # captions may cross these; enough stays visible


def points(o, dg, n=100):
    """Evenly spread points on the outside of one object, in the world."""
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    tris = [[e.matrix_world @ me.vertices[k].co for k in t.vertices] for t in me.loop_triangles]
    e.to_mesh_clear()
    area = [(b - a).cross(c - a).length / 2 for a, b, c in tris]
    if not tris or sum(area) == 0:
        return [], 0
    r, out = random.Random(3), []
    for a, b, c in r.choices(tris, area, k=n):
        u, v = sorted((r.random(), r.random()))
        out.append(a * u + b * (v - u) + c * (1 - v))
    return out, sum(area)


def solid(o, dg):
    """An arm part: its surface, and the planes of its faces (every part is a convex block)."""
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    at = [e.matrix_world @ v.co for v in me.vertices]
    turn = e.matrix_world.to_3x3().inverted().transposed()
    tree = BVHTree.FromPolygons(at, [p.vertices[:] for p in me.polygons])
    planes = [((turn @ p.normal).normalized(), at[p.vertices[0]]) for p in me.polygons if p.area > 1e-8]
    e.to_mesh_clear()
    return tree, planes


def depth(part, p):
    """How far a point is inside a part; negative = that far outside."""
    tree, planes = part
    out = max((p - at).dot(n) for n, at in planes)
    return -out if out <= 0 else -tree.find_nearest(p)[3]


def subject(cam, t):
    """The one the camera has settled on, if any."""
    now = [s for s, long in zip(cam.stops, cam.moves) if t >= s.start + long]
    return now[-1].who if now else None


def check(shot, actors, frames, cam):
    """Lines describing every item that is clipped, floating or hidden."""
    holders = [a for a in actors.values() if getattr(a, "held", None)]
    if not holders:
        return []
    sc, out, camera = bpy.context.scene, [], cam.o
    frames = list(frames)
    frames = sorted({frames[round(k * (len(frames) - 1) / 5)] for k in range(6)})
    for a in holders:
        worst = {"clip": (0, 0), "gap": (0, 0), "seen": (1, 0)}
        cut, text = [0, 0], [0, 0]
        for f in frames:
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            arms = {k: solid(o, dg) for k, o in a.mesh.items() if k.endswith(ARM)}
            items, mine = [], set(a.held)
            for o in a.held:
                if o.type in ("MESH", "FONT") and not o.hide_render:
                    pts, size = points(o, dg)
                    items += [(p, size) for p in pts]
            if not items:
                continue
            total = sum(w for _, w in items)
            clip = sum(w for p, w in items if any(depth(t, p) > .01 for t in arms.values())) / total
            hands = [t for k, t in arms.items() if k.endswith("Hand")]
            gap = min(-depth(t, p) for t in hands for p, _ in items)
            if gap > .02:  # also from the hands to the item: round things have few points close to a hand
                grid = [p for k, o in a.mesh.items() if k.endswith("Hand") for p in points(o, dg, 200)[0]]
                for tree in [solid(o, dg)[0] for o in a.held if o.type == "MESH" and not o.hide_render]:
                    gap = min(gap, *(tree.find_nearest(p)[3] for p in grid))
            gap = max(0, gap)
            eye, seen, front = camera.matrix_world.translation, 0, 0
            about = [a] if subject(cam, f / 30) is not a else actors.values()  # when the picture is about them, nobody else may be in the way either
            body = {o for x in about for o in x.root.children_recursive if o not in mine}
            where = [world_to_camera_view(sc, camera, p) for p, _ in items]
            inside = [0 < q.x < 1 and 0 < q.y < 1 and q.z > 0 for q in where]
            if sum(inside) < .3 * len(items):
                items = []  # the camera is looking at something else
            else:
                cut.append(sum(not 0 < q.x < 1 for q in where) / len(where))
                text.append(sum(.29 < q.y < .39 and .25 < q.x < .75 for q in where) / len(where))
            for (p, w), ok in zip(items, inside):
                if not ok:
                    continue
                ray = p - eye
                hit, at, _, _, o, _ = sc.ray_cast(dg, eye, ray.normalized(), distance=ray.length + .01)
                o = o.original if hit else None
                if hit and o in mine and (at - p).length > .02:
                    continue  # the far side of the item itself
                front += w
                seen += 0 if o in body else w
            for k, v, bad in (("clip", clip, max), ("gap", gap, max), ("seen", seen / front if front else 1, min)):
                worst[k] = bad(worst[k], (v, f))
        cut, text = sorted(cut)[-2], 0 if a.item in BIG else sorted(text)[-2]
        bad = [k for k, over in (("cut", cut > CUT), ("text", text > TEXT), ("clip", worst["clip"][0] > CLIP * (2.5 if a.item == "baby" else 1)), ("gap", worst["gap"][0] > GAP), ("seen", worst["seen"][0] < SEEN)) if over]
        out.append("HELD {} shot {}: {} holds {}: clip {:.0%} (frame {}), gap {:.0f} cm (frame {}), seen {:.0%} (frame {}), cut {:.0%}, text {:.0%}{}".format(
            "BAD" if bad else "ok", shot["id"], a.name, a.item, *worst["clip"], worst["gap"][0] * 100, worst["gap"][1], *worst["seen"], cut, text, "  <- " + ", ".join(bad) if bad else ""))
    return out
