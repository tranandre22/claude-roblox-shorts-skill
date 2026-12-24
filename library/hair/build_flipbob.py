"""Flipped bob: part a little off center, one big swept bang that curls under the eye and a small one that flicks out, smooth panels that tuck in at the neck and roll out into curls.

Every clump is one line: ([(angle, down, lift), ...], half width, options). Places and options: clumps.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clumps  # noqa: E402

NAME, COLOR, SIZE = "FlipBob_Hair", (.72, .40, .45), (.700, .560)
INSET = -.02

# from the back to the front, each a step higher than the last one; all end in a curl (radius, degrees, lean, neck).
# The sides stop above the shoulders; back and front run past them.
PANELS = {
    "back_1": ([(84, .04, .02), (268, .46, .03), (270, 1.00, .035), (270, 1.50, .03), (270, 1.98, .00)], .29, dict(curl=(.140, 330, 62, .40))),
    "back_r": ([(84, .06, .025), (298, .46, .04), (302, 1.00, .045), (301, 1.46, .04), (299, 1.82, .01)], .28, dict(curl=(.145, 330, 55, .42), tone=.96)),
    "back_l": ([(84, .06, .025), (238, .46, .04), (238, 1.00, .045), (239, 1.46, .04), (242, 1.88, .00)], .28, dict(curl=(.150, 320, -55, .42), tone=.96)),
    "side_r2": ([(84, .10, .03), (332, .44, .05), (333, .92, .06), (332, 1.30, .05), (329, 1.54, .02)], .27, dict(curl=(.125, 330, -50, .40))),
    "side_l2": ([(84, .10, .03), (208, .44, .05), (207, .92, .06), (208, 1.30, .05), (211, 1.52, .02)], .27, dict(curl=(.125, 330, 50, .40))),
    "side_r1": ([(84, .20, .03), (14, .46, .06), (3, .90, .075), (1, 1.28, .07), (0, 1.60, .02)], .26, dict(root=.9, curl=(.115, 330, -55, .40), tone=.96)),
    "side_l1": ([(84, .20, .03), (166, .46, .06), (177, .90, .075), (180, 1.28, .07), (180, 1.60, .02)], .26, dict(root=.9, curl=(.115, 330, 55, .40), tone=.96)),
    "front_r": ([(84, .38, .03), (42, .64, .06), (27, 1.02, .085), (27, 1.46, .10), (44, 1.98, .19)], .19, dict(root=.8, ridge=.3, curl=(.125, 330, -28, .50))),
    "front_l": ([(84, .38, .03), (134, .64, .06), (153, 1.02, .085), (152, 1.46, .10), (136, 2.06, .19)], .19, dict(root=.8, curl=(.130, 330, 28, .50))),
}

BANGS = {
    "small_1": ([(84, .54, .03), (66, .74, .11), (49, .97, .15), (34, 1.10, .17), (22, 1.10, .25)], .15, dict(ridge=.4)),
    "small_2": ([(84, .57, .04), (72, .82, .13), (58, 1.06, .175), (43, 1.22, .19), (30, 1.24, .27)], .11, dict(ridge=.4, tone=.95)),
    "big_1": ([(84, .50, .03), (112, .68, .10), (134, .98, .13), (145, 1.34, .14), (143, 1.58, .14)], .22, dict(curl=(.115, 290, -70, .50))),
    "big_2": ([(84, .57, .04), (100, .80, .12), (121, 1.04, .155), (138, 1.34, .17), (140, 1.52, .17)], .14, dict(curl=(.09, 270, -70, .60), tone=.95)),
}

# narrower strands combed over the panels: (between which two neighbours, how far from the first to the second, half width, extra lift, how much further the tip runs, curl)
STRANDS = [("back_1", "back_r", .30, .065, .017, .05, (.095, 330, 30, .85)), ("back_r", "side_r2", .40, .070, .017, -.13, (.090, 330, 0, .85)), ("side_r2", "side_r1", .45, .065, .017, .02, (.085, 330, -30, .85)), ("side_r1", "front_r", .45, .100, .017, -.22, (.080, 330, -40, .85)),
           ("back_1", "back_l", .52, .105, .017, -.03, (.095, 330, -30, .85)), ("back_l", "side_l2", .45, .065, .017, -.10, (.090, 330, 0, .85)), ("side_l2", "side_l1", .55, .070, .017, -.03, (.085, 330, 30, .85)), ("side_l1", "front_l", .40, .100, .017, -.24, (.080, 330, 40, .85))]

EDGE = [(0, 1.85), (30, 1.55), (62, .88), (84, .62), (112, .84), (150, 1.55), (180, 1.85), (212, 1.90), (270, 1.92), (328, 1.90), (360, 1.85)]


def between(one, two, k, up, run):
    pts = [tuple(x + ((y - x + 180) % 360 - 180 if i == 0 else y - x) * k for i, (x, y) in enumerate(zip(p, q))) for p, q in zip(one, two)]
    pts = [(a, d, lift + up * min(1, i)) for i, (a, d, lift) in enumerate(pts)]
    a, d, lift = pts[-1]
    return pts[:-1] + [(a, d + run, lift)]


def draw(m, light=False):
    n = dict(long=13 if light else 44, fine=not light)
    clumps.lock(m, [(84, .56, .01), (84, .30, .02), (270, .05, .03), (270, .40, .03), (270, .85, .0)], .09, ridge=.05, root=.8, bulge=.04, **{**n, "long": 10 if light else 30})  # fills the part
    for pts, w, o in PANELS.values():
        clumps.lock(m, pts, w, **{**dict(ridge=-.3, root=.5, peak=.35, full=3, bulge=.12), **o}, **n)
    for one, two, k, w, up, run, curl in STRANDS:
        clumps.lock(m, between(PANELS[one][0], PANELS[two][0], k, up, run), w, ridge=.2, bulge=.34, root=.2, peak=.45, full=3, curl=curl, **n)
    for pts, w, o in BANGS.values():
        clumps.lock(m, pts, w, **{**dict(ridge=-.4, root=.35, peak=.45, full=2.2, bulge=.14), **o}, **n)
    clumps.lock(m, [(200, .10, .02), (150, .04, .05), (84, .12, .07)], .038, **{**n, "long": 11 if light else 34}, ridge=.2, root=.5, bulge=.3, full=2.4, curl=(.15, 215, 20, .9))  # the loop on the crown


if __name__ == "__main__":
    clumps.save(sys.modules["__main__"], os.path.join(HERE, "flipbob.blend"))
