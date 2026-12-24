"""Loop buns: center part, two high buns of three fanned loops, arched wispy fringe, curved cheek locks.

Rebuild loopbuns.blend:  Blender -b -P library/hair/build_loopbuns.py
Every clump is one line: ([(angle, down, lift), ...], half width, options). Places and options: clumps.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clumps  # noqa: E402

NAME, COLOR, SIZE = "LoopBuns_Hair", (.76, .63, .49), (.715, .60)
INSET = -.006 # how far the under-layer sits below the clumps

from mathutils import Vector  # noqa: E402

BUN = (-16, .56)  # where the character's right bun sits; the left one is mirrored

# written for the character's right; draw() mirrors them to the left
BOTH = {
    # --- sleek panels gathered up into the bun, from the hairline, and falling from it to the neck
    "pull_1": ([(88, .42, .00), (62, .40, .02), (24, .44, .03), BUN + (.02,)], .19, dict(ridge=.3, root=.9, peak=.3, bulge=.16)),
    "pull_2": ([(58, .84, .01), (36, .74, .03), (8, .62, .04), BUN + (.02,)], .21, dict(ridge=.3, root=.95, peak=.3, bulge=.2, tone=.93)),
    "pull_3": ([(26, 1.32, .01), (16, 1.08, .03), (0, .80, .04), BUN + (.02,)], .23, dict(ridge=.25, root=.95, peak=.3, bulge=.2)),
    "pull_4": ([BUN + (.02,), (-8, .90, .04), (-6, 1.32, .02), (-8, 1.62, .03), (-1, 1.84, .07)], .21, dict(ridge=.3, root=.25, peak=.5, bulge=.22, tone=.93)),
    "pull_5": ([BUN + (.02,), (-24, .92, .03), (-27, 1.36, .025), (-30, 1.70, .02), (-23, 1.95, .05)], .24, dict(ridge=.3, root=.25, peak=.5, bulge=.2)),
    "pull_6": ([BUN + (.02,), (-42, .90, .04), (-50, 1.36, .03), (-55, 1.74, .02), (-48, 2.03, .04)], .25, dict(ridge=.3, root=.25, peak=.5, bulge=.2, tone=.93)),
    "pull_7": ([BUN + (.02,), (-60, .84, .025), (-77, 1.24, .025), (-81, 1.72, .02), (-75, 2.07, .03)], .27, dict(ridge=.3, root=.25, peak=.5, bulge=.18)),
    "pull_8": ([(-97, .80, .012), (-74, .73, .03), (-44, .56, .04), BUN + (.02,)], .27, dict(ridge=.25, root=.95, peak=.3, bulge=.12, tone=.96)),
    "pull_9": ([(-104, .34, .012), (-66, .32, .03), (-28, .38, .04), BUN + (.02,)], .26, dict(ridge=.25, root=.95, peak=.3, bulge=.10)),
    "pull_10": ([(90, .07, .01), (28, .16, .03), (-2, .34, .04), BUN + (.02,)], .27, dict(ridge=.25, root=.95, peak=.3, bulge=.10, tone=.98)),
    # --- cheek locks: a curtain from the parting, longest at the ear, tips curling to the face
    "cheek_1": ([(88, .46, .05), (64, .66, .12), (47, .98, .12), (40, 1.32, .09), (48, 1.62, .04)], .125, dict(ridge=.35)),
    "cheek_2": ([(87, .45, .015), (53, .65, .065), (32, .98, .07), (25, 1.40, .065), (36, 1.82, .04)], .14, dict(ridge=.35, tone=.93, bulge=.2)),
    "cheek_3": ([(86, .43, -.01), (42, .62, .03), (16, .98, .035), (8, 1.46, .05), (21, 1.94, .07)], .14, dict(ridge=.3, bulge=.18)),
    "cheek_4": ([(84, .42, -.03), (36, .62, .005), (4, .98, .01), (-5, 1.40, .05), (3, 1.74, .10)], .11, dict(ridge=.3, tone=.93, bulge=.2)),
}

# fringe: narrow blades from the parting; together the ends make an arch over the eyes
FRINGE = [  # angle at the end, down at the end, half width, blunt, tone
    (67, 1.20, .040, 0, .94), (73, 1.12, .062, .45, 1), (80, 1.09, .050, .5, .93), (87, 1.06, .062, .5, 1), (95, 1.07, .055, .5, .94), (102, 1.10, .058, .45, 1), (108, 1.13, .045, .4, .93), (114, 1.21, .036, 0, 1),
]

# loose wisps, different on each side
WISPS = {
    "ear_r1": ([(18, .98, .06), (4, 1.12, .14), (-10, 1.10, .20), (-20, .92, .14)], .020, {}),
    "ear_r2": ([(14, 1.20, .06), (-4, 1.36, .20), (-6, 1.66, .24), (6, 1.98, .12)], .034, {}),
    "ear_l1": ([(164, 1.12, .06), (182, 1.30, .18), (188, 1.56, .23), (176, 1.90, .13)], .036, {}),
    "ear_l2": ([(162, .92, .06), (178, 1.02, .16), (194, .98, .18), (204, .82, .10)], .018, {}),
}

EDGE = [(0, 1.50), (28, 1.30), (58, .84), (90, .50), (122, .84), (152, 1.30), (180, 1.52), (212, 1.74), (270, 1.80), (328, 1.74), (360, 1.50)]

# one bun, seen from its own middle: (out, forward, up) directions for the right side
LOOPS = [  # points to, opens to, length, breadth, half width, tone, twist
    ((.95, .40, .25), (-.3, .2, 1), .46, .25, .185, 1, .05),
    ((.22, .16, 1.0), (1, .2, -.2), .48, .25, .185, .95, -.05),
    ((.66, -.72, .55), (-.4, .2, 1), .45, .24, .185, .92, .04),
    # smaller ones inside, so the bun looks full
    ((.62, .30, .72), (-.6, .3, .6), .36, .17, .150, .86, .08),
    ((.80, -.20, .55), (0, 1, .1), .37, .18, .140, .88, -.06),
]
ENDS = [  # hair ends slipping out of the bun: path as (out, forward, up), half width
    ([(.16, .10, .26), (.17, .19, .42), (.13, .24, .56), (.03, .25, .66)], .013),
    ([(.17, .10, .26), (.22, .19, .42), (.23, .25, .58), (.17, .27, .71)], .015),
    ([(.18, .10, .26), (.28, .18, .40), (.34, .23, .51), (.36, .24, .62)], .011),
    ([(.06, .04, .00), (.20, .14, -.10), (.30, .16, -.26), (.44, .14, -.36)], .030),
]


def draw(m, light=False):
    n = dict(long=5 if light else 22, fine=not light)
    for pts, w, o in BOTH.values():
        clumps.lock(m, pts, w, **o, **n)
        clumps.lock(m, [(180 - a, d, u) for a, d, u in pts], w, **{**o, "ridge": -o["ridge"]}, **n)
    for a, d, w, blunt, tone in FRINGE:
        clumps.lock(m, [(90 + (a - 90) * .25, .46, .04), (90 + (a - 90) * .7, .72, .06), (a, .94, .03), (a, d, -.01)], w, ridge=.2 if a < 90 else -.2, root=.5, peak=.5, blunt=blunt, tone=tone, bulge=.35, thin=light, **n)
    for pts, w, o in WISPS.values():
        clumps.lock(m, pts, w, ridge=.2, bulge=.8, thin=True, tone=1, **{**n, "long": 5 if light else 18}, **o)
    clumps.lock(m, [(270, .06, .015), (270, .5, .028), (270, .9, .026), (270, 1.35, .0)], .10, ridge=.05, root=.8, bulge=.04, **n)  # fills the parting at the back
    for s in (1, -1):
        base = clumps.surf(*BUN)
        base = Vector((base.x * s, base.y, base.z))

        def turn(v):
            return Vector((v[0] * s, v[1], v[2]))
        for to, opens, length, breadth, w, tone, twist in LOOPS:
            clumps.loop(m, base, turn(to), turn(opens), length, breadth, w, tone=tone, twist=twist * s, thick=.055, long=9 if light else 26)
        for k, (path, w) in enumerate(ENDS):
            clumps.strand(m, [base + turn(p) * (1 if s > 0 else (.94, .9, 1.06, .92)[k]) for p in path], w, long=4 if light else 16)


if __name__ == "__main__":
    clumps.save(sys.modules["__main__"], os.path.join(HERE, "loopbuns.blend"))
