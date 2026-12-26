#!/usr/bin/env python3
"""Finished face images: eyes + brows + a drawn mouth (+ tears, blush...) = one picture, listed in library/faces/art/faces.json.

  .venv/bin/python scripts/pictures.py        redraw library/faces/art/mouths/ and library/faces/art/faces/<set>/<name>.png

faces.json: "faces" = name: [eyes, brows, mouth, extras...] with the numbers of the cut pairs (library/faces/art/eyes/); "sets" = own versions per eye set.
Every picture has the same frame (1.2 x .9 of the head, 1000 pixels per unit, eye line .36 from the top), so swapping never jumps.
"""
import json
import math
import os
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

import lib
from cutfaces import ART, PX, UP, W, blobs, box, grow, paint

H, MOUTH = .9, .3  # height of the frame; how far the mouth sits under the eye line
INKS = {"gold": "#36201B", "dark": "#1E1B1A"}
INK, DEEP, TONGUE, TEETH = "#36201B", "#5A2430", "#D9838C", "#FBF6EC"
S = 3  # drawn larger, then shrunk, for smooth edges


class Pen:
    def __init__(self, ink=INK):
        self.ink = ink
        self.im = Image.new("RGBA", (int(W * PX) * S, int(H * PX) * S), (54, 32, 27, 0))
        self.d = ImageDraw.Draw(self.im)

    def at(self, x, z):
        return (x + W / 2) * PX * S, (UP - z) * PX * S

    def line(self, pts, width, taper=1, color=None):
        """An ink line, thick in the middle and pointed at the ends."""
        n, up, dn = len(pts), [], []
        for i, (x, z) in enumerate(pts):
            (a, b), (c, d) = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
            m = math.hypot(c - a, d - b) or 1
            w = width / 2 * (1 - taper + taper * math.sin(math.pi * i / (n - 1)) ** .7)
            up.append(self.at(x - (d - b) / m * w, z + (c - a) / m * w))
            dn.append(self.at(x + (d - b) / m * w, z - (c - a) / m * w))
        self.d.polygon(up + dn[::-1], fill=color or self.ink)

    def fill(self, pts, color):
        self.d.polygon([self.at(*p) for p in pts], fill=color)

    def done(self):
        return self.im.resize((int(W * PX), int(H * PX)), Image.LANCZOS)

    def bigger(self, k):
        """Grow around the mouth, so it reads on a phone."""
        cx, cy = self.at(0, -MOUTH)
        w, h = self.im.size
        self.im = self.im.transform((w, h), Image.AFFINE, (1 / k, 0, cx - cx / k, 0, 1 / k, cy - cy / k), Image.BICUBIC)
        return self


def curve(w, bend=0, tilt=0, wave=0, cat=0, x=0, z=-MOUTH, n=61):
    """A mouth line: bend + = smile, - = frown."""
    out = []
    for i in range(n):
        t = 2 * i / (n - 1) - 1
        out.append((x + w * t, z + bend * (t * t - .5) + tilt * t + wave * math.sin(t * 8) - cat * abs(math.sin(math.pi * t))))
    return out


def opened(pen, top, depth, tongue=.45, teeth=None, square=2.2):
    """An open mouth hanging from the line `top`."""
    n = len(top)
    low = [(x, z - depth * (1 - abs(2 * i / (n - 1) - 1) ** square) ** .8) for i, (x, z) in enumerate(top)]
    pen.fill(top + low[::-1], DEEP)
    if tongue:
        mid = [(x, l + (z - l) * tongue * max(0, 1 - (2 * i / (n - 1) - 1) ** 2 * 1.5)) for i, ((x, z), (_, l)) in enumerate(zip(top, low))]
        pen.fill(mid + low[::-1], TONGUE)
    if teeth == "row":
        pen.fill(top + [(x, z - min(.022, z - l)) for (x, z), (_, l) in zip(top, low)][::-1], TEETH)
    if teeth == "fangs":
        for i in (int(n * .2), int(n * .8)):
            (x, z) = top[i]
            pen.fill([(x - .013, z), (x + .013, z), (x, z - .032)], TEETH)
    pen.line(top, .011, .5)
    pen.line(low, .011, .5)


def mouth(name, ink=INK):
    p = Pen(ink)
    line = {"neutral": curve(.042), "smile": curve(.075, .03), "smirk": curve(.075, .022, .014, x=.015), "frown": curve(.05, -.022),
            "pout": curve(.026, -.026), "wavy": curve(.065, -.006, wave=.009), "cat": curve(.062, .018, cat=.02)}
    if name in line:
        p.line(line[name], .0125, .85)
    elif name == "smile_open":
        opened(p, curve(.075, .02, z=-.285), .055)
    elif name == "laugh":
        opened(p, curve(.095, .024, z=-.265), .095, teeth="row")
    elif name == "grin":
        opened(p, curve(.095, .034, .006, z=-.285), .03, 0, "row")
    elif name == "shout":
        opened(p, curve(.075, -.02, z=-.275), .075, .4, "fangs", 3)
    elif name == "gasp":
        opened(p, curve(.03, -.03, z=-.275), .055, .3)
    elif name == "grit":
        top = curve(.07, -.012, z=-.285)
        low = [(x, z - .034) for x, z in top]
        p.fill(top + low[::-1], TEETH)
        for k in range(10, 60, 10):
            p.line([top[k], low[k]], .005, 0)
        for q in (top, low, [top[0], low[0]], [top[-1], low[-1]]):
            p.line(q, .0095, .3 if len(q) > 2 else 0)
        p.line([(top[0][0] - .012, top[0][1] - .017 + .02), (top[0][0], top[0][1])], .008, 0)
    elif name == "talk":
        opened(p, curve(.042, .006, z=-.283), .038, .5)
    return p.bigger(1.25).done()


MOUTHS = "neutral smile smirk frown pout wavy cat smile_open laugh grin shout gasp grit talk".split()


def eye(group, name, brow=False):
    return Image.open(os.path.join(ART, "eyes", "{}_{}{}.png".format(group, name, "~brow" if brow else ""))).convert("RGBA")


def wide(group):
    """Shocked eyes: pair 11 made taller, its iris painted out and a small one put in the middle."""
    a = np.asarray(eye(group, "11")).astype(float)
    h, w = a.shape[:2]
    light, solid = a[..., :3].min(2) > 140, a[..., 3] > 128
    whites = sorted(blobs(light & solid), key=lambda b: -sum(q - p for _, p, q in b))[:2]
    pen, spots = Pen(), []
    for b in whites:
        left = box(b)[0] < w / 2
        half = np.zeros((h, w), bool)
        half[:, :w // 2] = left
        half[:, w // 2:] = not left
        own = max(blobs(solid & half), key=lambda b: sum(q - p for _, p, q in b))
        top = np.full(w, h)
        for y, p, q in own:
            top[p:q] = np.minimum(top[p:q], y)
        x0, y0, x1, y1 = box(b)
        ends, hole = {}, np.zeros((h, w), bool)
        for y, p, q in b:
            ends[y] = max(ends.get(y, 0), q) if left else min(ends.get(y, w), p)
        for y, p, q in own:  # everything on the nose side of the white is iris
            if y in ends:
                p2, q2 = (max(p, ends[y] - 3), q) if left else (p, min(q, ends[y] + 3))
                hole[y, p2:max(p2, q2)] = True
            elif y >= y1 - 25:
                hole[y, p:q] = (np.arange(p, q) > x1 - 25) if left else (np.arange(p, q) < x0 + 25)
        rows = np.arange(h)[:, None]
        under = top[None, :] + 47  # the lid keeps its thickness
        iris = max(blobs(hole & (rows > under)), key=lambda b: sum(q - p for _, p, q in b))
        inside = grow(grow(paint((h, w), list(iris) + list(b)), 5), -5)  # old white and new white as one flat area
        shade = rows < under + 34
        a[inside, :3] = np.where(shade[..., None], (208, 184, 174), (249, 238, 228))[inside]
        a[inside, 3] = 255
        ys, xs = np.nonzero(inside)
        side = [(xs[ys == y].max() if left else xs[ys == y].min(), y) for y in range(ys.min(), ys.max() - 14, 6)]
        low = [(x, ys[xs == x].max()) for x in range(xs.min() + 8, xs.max() - 8, 6)]
        rim = side + (low[::-1] if left else low)
        spots.append(((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2 + 6, rim))
    tall = 1.2
    line = UP * PX
    pic = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).transform((w, h), Image.AFFINE, (1, 0, 0, 0, 1 / tall, line - line / tall), Image.BICUBIC)
    base = Image.new("RGBA", (int(W * PX), int(H * PX)), rgba(INKS[group], 0))
    base.paste(pic, (0, 0))
    down = lambda y: line + (y - line) * tall
    xz = lambda x, y: (x / PX - W / 2, UP - y / PX)
    ink = INKS[group]
    for x, y, rim in spots:
        pen.line([xz(p, down(q)) for p, q in rim], .009, .4, ink)
        cx, cz = xz(x, down(y))
        ring = lambda rx, rz, dz=0, lo=0, hi=1: [(cx + rx * math.cos(2 * math.pi * (lo + (hi - lo) * k / 60)), cz + dz + rz * math.sin(2 * math.pi * (lo + (hi - lo) * k / 60))) for k in range(61)]
        if group == "gold":
            pen.fill(ring(.044, .054), ink)
            pen.fill(ring(.037, .047), "#5A3414")
            pen.fill(ring(.037, .047, 0, .47, 1.03), "#D39B2E")
            pen.fill(ring(.024, .02, -.024), "#F0C964")
            pen.fill(ring(.014, .02), ink)
            pen.fill(ring(.009, .011, .026), "#FFF8EA")
        else:
            pen.fill(ring(.044, .054), "#0F0E0E")
            pen.fill(ring(.037, .047), "#302F2F")
            pen.fill(ring(.037, .047, 0, .03, .47), "#242323")
    return Image.alpha_composite(base, pen.done())


def arcs(group):
    """Eyes closed by a big smile."""
    p = Pen()
    for out in (-1, 1):
        pts = [(out * (.29 + .15 * t), .008 + .062 * (1 - t * t) + .012 * t) for t in (i / 30 - 1 for i in range(61))]
        size = [.013 + .017 * i / 60 for i in range(61)]
        p.fill([(x, z + s / 2) for (x, z), s in zip(pts, size)] + [(x, z - s / 2) for (x, z), s in zip(pts, size)][::-1], INKS[group])
        for t, far in ((.72, .036), (.97, .05)) if group == "gold" else ():  # outer lashes
            x, z = out * (.29 + .15 * t), .008 + .062 * (1 - t * t) + .012 * t
            p.fill([(x, z + .011), (x + out * far, z + .5 * far), (x, z - .011)], INKS[group])
    return p.done()


def extra(name):
    """Things on top of a face: tears, sweat, blush, sparkle."""
    p = Pen()
    if name == "tears":
        for s in (-1, 1):
            for x, top, low, r in ((.26, -.075, -.25, .026), (.355, -.07, -.17, .017)):
                for grow, color in ((.006, "#5FA8D3"), (0, "#C6EAFB")):
                    a = r + grow
                    p.fill([(s * x - a * .55, top + grow), (s * x + a * .55, top + grow)] + [(s * x + a * math.cos(k * math.pi / 20), low - a * 1.2 * math.sin(k * math.pi / 20)) for k in range(21)], color)
                p.fill([(s * x - r * .5 + .006 * math.cos(k / 3), low + .012 * math.sin(k / 3)) for k in range(19)], "#FFFFFF")
    if name == "sweat":
        for grow, color in ((.007, "#5FA8D3"), (0, "#C6EAFB")):
            a = .026 + grow
            p.fill([(.4, -.135 + grow * 2)] + [(.4 + a * math.cos(k * math.pi / 20), -.21 - a * math.sin(k * math.pi / 20)) for k in range(21)], color)
    if name == "sparkle":
        for x, z, r in ((.42, -.19, .046), (-.42, -.18, .05), (-.35, -.26, .026), (.36, -.27, .022)):
            for g, color in ((1.35, "#E09A1E"), (1, "#FFE98A")):
                p.fill([(x + r * g * (1 if k % 2 == 0 else .3) * math.cos(k * math.pi / 4), z + r * g * (1 if k % 2 == 0 else .3) * math.sin(k * math.pi / 4)) for k in range(8)], color)
    im = p.done()
    if name == "blush":
        x, y = np.meshgrid((np.arange(int(W * PX)) + .5) / PX - W / 2, UP - (np.arange(int(H * PX)) + .5) / PX)
        d = np.minimum(((x - .3) / .1) ** 2, ((x + .3) / .1) ** 2) + ((z := y + .185) / .042) ** 2
        a = np.clip(1.25 - d, 0, 1) * .42
        im = Image.fromarray(np.dstack([np.full_like(a, c) for c in (232, 92, 104)] + [a * 255]).astype(np.uint8), "RGBA")
    return im


def rgba(color, a):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) + (a,)


def build(group, eyes, brows, lips, add, low=0):
    """eyes: a pair number, "left|right" from two pairs, "wide" or "arcs". Same for brows."""
    out = Image.new("RGBA", (int(W * PX), int(H * PX)), rgba(INKS[group], 0))
    for name, brow in ((eyes, False), (brows, True)):
        for part, x in zip(name.split("|"), (0, W * PX / 2)):
            pic = wide(group) if part == "wide" else arcs(group) if part == "arcs" else eye(group, part, brow)
            if "|" in name:
                pic = pic.crop((int(x), 0, int(x + W * PX / 2), pic.size[1]))
            layer = Image.new("RGBA", out.size, rgba(INKS[group], 0))
            layer.paste(pic, (int(x), int((-.035 if eyes == "wide" else 0) * PX) if brow else int(low * PX)))
            out = Image.alpha_composite(out, layer)
    for name in add:
        out = Image.alpha_composite(out, extra(name)) if name != "blush" else Image.alpha_composite(extra(name), out)
    return Image.alpha_composite(out, mouth(lips, INKS[group]))


def save(pic, path):
    pic.quantize(200, Image.Quantize.FASTOCTREE).save(path, optimize=True)


def finish(job):
    group, name, (eyes, brows, lips, *add) = job
    path = os.path.join(ART, "faces", group, name)
    save(build(group, eyes, brows, lips, add), path + ".png")
    save(build(group, eyes, brows, "laugh" if lips == "laugh" else "talk", add), path + "~talk.png")
    save(build(group, "06", brows, lips, add, .022), path + "~blink.png")  # the same lips: a mouth that shuts on a blink looks like speech


def main():
    book = json.load(open(os.path.join(ART, "faces.json")))
    jobs = []
    for group, own in book["sets"].items():
        for d in ("faces", "mouths"):
            os.makedirs(os.path.join(ART, d, group), exist_ok=True)
        for m in MOUTHS:
            save(mouth(m, INKS[group]), os.path.join(ART, "mouths", group, m + ".png"))
        jobs += [(group, name, own.get(name, parts)) for name, parts in book["faces"].items()]
    with Pool(4) as pool:
        pool.map(finish, jobs)
    print(len(jobs), "faces in", os.path.join(ART, "faces"))


if __name__ == "__main__":
    main()
