"""Sidepart: a neat side part. Broad smooth clumps sweep over the top and end in points above a close undercut with long sideburns.

Rebuild:  .venv/bin/python scripts/hairlab.py save sidepart
Every clump is one line: ([(angle, down, lift), ...], half width, options). Places and options: clumps.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clumps  # noqa: E402

NAME, COLOR, SIZE = "Sidepart_Hair", (.68, .46, .28), (.652, .548)
INSET = -.002  # raised, or the edge of the head shows along the part

# the part runs from (50, .9) at the forehead to (-42, .7) at the back, on the character's right
OVER = {  # over the top to the character's left, front to back
    "over_1": ([(52, .93, -.028), (72, .82, .02), (100, .78, .035), (130, .90, .035), (152, 1.14, .05)], .15),
    "over_2": ([(46, .84, -.014), (74, .62, .04), (110, .58, .055), (142, .80, .05), (163, 1.16, .055)], .17),
    "over_3": ([(40, .74, -.014), (72, .42, .05), (130, .44, .07), (159, .78, .062), (177, 1.18, .06)], .18),
    "over_4": ([(31, .66, -.014), (58, .26, .05), (158, .38, .068), (178, .78, .06), (191, 1.20, .06)], .18),
    "over_5": ([(18, .60, -.014), (24, .16, .045), (190, .34, .062), (195, .78, .055), (205, 1.22, .06)], .18),
    "over_6": ([(3, .57, -.014), (-22, .14, .04), (214, .40, .058), (212, .80, .05), (220, 1.24, .06)], .18),
    "over_7": ([(-13, .57, -.014), (-50, .24, .035), (236, .48, .05), (230, .84, .045), (236, 1.27, .058)], .175),
    "over_8": ([(-28, .60, -.014), (-62, .40, .03), (257, .60, .045), (249, .90, .04), (253, 1.29, .055)], .165),
    "over_9": ([(-39, .64, -.014), (-68, .56, .025), (276, .76, .04), (267, 1.00, .035), (270, 1.31, .055)], .155),
    "over_10": ([(-46, .66, -.014), (-66, .70, .018), (-76, .90, .028), (286, 1.10, .025), (289, 1.33, .05)], .145),
}
SIDE = {  # down the short side, front to back
    "side_1": ([(50, .96, -.052), (38, 1.02, -.014), (21, 1.09, .00), (3, 1.22, .02)], .12),
    "side_2": ([(45, .85, -.008), (29, .90, .00), (9, 1.00, .01), (-8, 1.22, .03)], .14),
    "side_3": ([(35, .75, -.008), (16, .78, .007), (-5, .95, .018), (-20, 1.24, .037)], .145),
    "side_4": ([(19, .69, -.008), (1, .73, .015), (-17, .95, .025), (-32, 1.25, .043)], .14),
    "side_5": ([(2, .65, -.008), (-16, .74, .015), (-31, .97, .025), (-45, 1.28, .045)], .14),
    "side_6": ([(-15, .65, -.008), (-32, .78, .013), (-45, 1.00, .022), (-57, 1.30, .045)], .14),
    "side_7": ([(-30, .66, -.008), (-46, .81, .007), (-57, 1.03, .018), (-67, 1.32, .045)], .14),
}
# narrower strands combed over the big clumps: (between which two neighbours, how far from the first to the second, half width, extra lift, how much further the tip runs)
STRANDS = [("over_1", "over_2", .08, .050, .020, .07), ("over_1", "over_2", .55, .055, .024, .02), ("over_2", "over_3", .30, .045, .026, -.03), ("over_2", "over_3", .72, .060, .022, .12), ("over_3", "over_4", .50, .055, .026, .03),
           ("over_4", "over_5", .35, .045, .024, .13), ("over_4", "over_5", .75, .060, .028, -.02), ("over_5", "over_6", .55, .055, .024, .11), ("over_6", "over_7", .40, .050, .026, .02),
           ("over_7", "over_8", .55, .055, .024, .12), ("over_8", "over_9", .50, .050, .024, .03),
           ("side_1", "side_2", .55, .045, .020, .04), ("side_3", "side_4", .20, .045, .020, .08), ("side_4", "side_5", .40, .050, .020, .03), ("side_5", "side_6", .60, .045, .020, .06)]

EDGE = [(0, .98), (35, .92), (62, .80), (92, .75), (120, .80), (145, .95), (180, 1.02), (270, 1.12), (360, .98)]
# hairline, sideburn, ear, neck (and back again on the other side)
SHAVED = [(0, 1.35), (12, 1.40), (20, 1.52), (25, 1.74), (31, 1.75), (36, 1.46), (43, 1.16), (54, .96), (72, .89), (92, .87), (112, .89), (128, .96), (137, 1.16), (144, 1.46), (149, 1.75),
          (155, 1.74), (160, 1.52), (168, 1.40), (180, 1.35), (194, 1.40), (210, 1.62), (226, 1.84), (270, 1.92), (314, 1.84), (330, 1.62), (346, 1.40), (360, 1.35)]


def between(one, two, k, up, run):
    pts = [tuple(x + (y - x) * k for x, y in zip(p, q)) for p, q in zip(one, two)]
    pts = [(a, d, lift + up * min(1, i)) for i, (a, d, lift) in enumerate(pts)]
    a, d, lift = pts[-1]
    return pts[:-1] + [(a, d + run, lift)]


def draw(m, light=False):
    clumps.shave(m, SHAVED, light=light, tone=.74)
    n = dict(long=8 if light else 28, fine=not light)
    for pts, w in SIDE.values():
        clumps.lock(m, pts, w, ridge=.5, bulge=.12, root=.55, peak=.5, full=1.9, **n)
    for pts, w in OVER.values():
        clumps.lock(m, pts, w, ridge=-.55, bulge=.13, root=.65, peak=.5, full=2.0, **n)
    both = {**OVER, **SIDE}
    for one, two, k, w, up, run in STRANDS:
        clumps.lock(m, between(both[one][0], both[two][0], k, up, run), w, ridge=-.4 if one in OVER else .4, bulge=.22, root=.25, peak=.45, full=2.4, **n)


if __name__ == "__main__":
    clumps.save(sys.modules["__main__"], os.path.join(HERE, "sidepart.blend"))
