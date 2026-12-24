#!/usr/bin/env python3
"""Paint a character's skin texture from its list of paint layers, using the rig's own UV layout.

  .venv/bin/python scripts/paint.py hero            writes the texture and prints its path
  .venv/bin/python scripts/preview.py hero          paints and shows it on the rig (front, side, back)

A layer is {"on": region, "side": ..., "shape": ..., "color": ...}; every option is in references/characters.md.
"""
import hashlib
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import lib

LAYOUT = lib.read("rig", "layout.json")
SPOT = {(p["part"], p["side"]): p for p in LAYOUT["panels"]}
ROUND = ("front", "right", "back", "left")
ARM, LEG = ["UpperArm", "LowerArm", "Hand"], ["UpperLeg", "LowerLeg", "Foot"]


def limbs(names):
    return [[s + n for n in names] for s in ("Right", "Left")]


REGIONS = {"head": [["Head"]], "chest": [["UpperTorso"]], "hips": [["LowerTorso"]], "torso": [["UpperTorso", "LowerTorso"]],
           "arms": limbs(ARM), "sleeves": limbs(ARM[:2]), "upper arms": limbs(ARM[:1]), "forearms": limbs(ARM[1:2]), "hands": limbs(ARM[2:]),
           "legs": limbs(LEG), "trousers": limbs(LEG[:2]), "thighs": limbs(LEG[:1]), "shins": limbs(LEG[1:2]), "feet": limbs(LEG[2:])}
REGIONS["body"] = REGIONS["torso"] + REGIONS["arms"] + REGIONS["legs"]
REGIONS["all"] = REGIONS["head"] + REGIONS["body"]
SHAPES = ["fill", "rect", "oval", "line", "poly", "star", "heart", "bolt", "moon", "stripes", "checks", "dots", "gradient", "text", "image",
          "splash", "flames", "cracks", "camo", "scales", "stitches"]


def find(on):
    out = []
    for name in [on] if isinstance(on, str) else on:
        for i, side in enumerate(("right ", "left ")):
            if name.startswith(side) and name[len(side):] in REGIONS or name.startswith(side) and name[len(side):] + "s" in REGIONS:
                key = name[len(side):]
                out.append(REGIONS[key if key in REGIONS else key + "s"][i])
                break
        else:
            if name not in REGIONS:
                sys.exit("STOP: unknown paint region '{}'. Use: {} (or 'left arm', 'right leg'...)".format(name, ", ".join(REGIONS)))
            out += REGIONS[name]
    return out


def star(n, inner):
    return [(math.sin(i * math.pi / n) * (1 if i % 2 == 0 else inner), math.cos(i * math.pi / n) * (1 if i % 2 == 0 else inner)) for i in range(2 * n)]


OUTLINES = {
    "bolt": [(.2, 1), (-.6, -.1), (-.05, -.1), (-.3, -1), (.6, .2), (.05, .2)],
    "heart": [(math.sin(a) ** 3, (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 15 + .1) for a in (i * math.tau / 60 for i in range(60))],
    "moon": [(math.cos(a), math.sin(a)) for a in (math.radians(40 + 7 * i) for i in range(41))]
            + [(.35 + .78 * math.cos(a), .02 + .78 * math.sin(a)) for a in (math.radians(302 - 6.2 * i) for i in range(39))],
}


def stamp(layer, w, h, seed):
    """One layer drawn on a side of w x h pixels: returns an L mask (or an RGBA picture)."""
    shape, r = layer.get("shape", "fill"), random.Random(seed)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    cx, cy = layer.get("at", [0, 0])
    cx, cy = (cx + 1) / 2 * w, (1 - cy) / 2 * h
    size = layer.get("size", .5)
    sw, sh = (size[0] * w, size[1] * h) if isinstance(size, list) else (size * min(w, h),) * 2
    turn = math.radians(layer.get("rotate", 0))
    thick = max(1, layer.get("width", .06) * min(w, h))

    def put(pts):
        out = []
        for x, y in pts:
            x, y = x * sw / 2, y * sh / 2
            out.append((cx + x * math.cos(turn) + y * math.sin(turn), cy - (y * math.cos(turn) - x * math.sin(turn))))
        return out

    def trail(pts, wide):
        d.line(pts, fill=255, width=round(wide), joint="curve")
        for x, y in pts:
            d.ellipse((x - wide / 2, y - wide / 2, x + wide / 2, y + wide / 2), fill=255)

    if shape == "fill":
        d.rectangle((0, 0, w, h), fill=255)
    elif shape == "rect":
        k = layer.get("round", 0)
        pts = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        if k:
            q = k * min(sw, sh)
            a, b = 1 - q / max(sw, 1), 1 - q / max(sh, 1)
            pts = [(sx * a + (1 - a) * math.cos(t), sy * b + (1 - b) * math.sin(t)) for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
                   for t in (math.radians(t0 + 10 * i) for i in range(10))]
        d.polygon(put(pts), fill=255)
    elif shape == "oval":
        d.polygon(put([(math.cos(i * math.tau / 90), math.sin(i * math.tau / 90)) for i in range(90)]), fill=255)
        if "ring" in layer:
            k = 1 - layer["ring"]
            d.polygon(put([(k * math.cos(i * math.tau / 90), k * math.sin(i * math.tau / 90)) for i in range(90)]), fill=0)
    elif shape in ("star", *OUTLINES):
        d.polygon(put(star(layer.get("points", 5), layer.get("inner", .45)) if shape == "star" else OUTLINES[shape]), fill=255)
    elif shape == "poly":
        d.polygon([((x + 1) / 2 * w, (1 - y) / 2 * h) for x, y in layer["points"]], fill=255)
    elif shape in ("line", "stitches"):
        pts = [((x + 1) / 2 * w, (1 - y) / 2 * h) for x, y in layer["points"]]
        if shape == "line":
            trail(pts, thick)
        else:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                n = max(1, round(math.hypot(x1 - x0, y1 - y0) / (thick * 4)))
                for i in range(n):
                    a, b = (i + .2) / n, (i + .75) / n
                    trail([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], thick)
    elif shape == "stripes":
        n, duty = layer.get("count", 5), layer.get("fill", .5)
        span, over = (w if layer.get("upright") else h) / n, max(w, h)
        lean = layer.get("lean", 0) * over
        for i in range(-n, 2 * n):
            a, b = i * span, (i + duty) * span
            d.polygon([(a, 0), (b, 0), (b + lean, h), (a + lean, h)] if layer.get("upright") else [(0, a), (0, b), (w, b + lean), (w, a + lean)], fill=255)
    elif shape == "checks":
        q = w / layer.get("count", 6)
        for i in range(int(w / q) + 1):
            for j in range(int(h / q) + 1):
                if (i + j) % 2:
                    d.rectangle((i * q, j * q, (i + 1) * q, (j + 1) * q), fill=255)
    elif shape == "dots":
        q = w / layer.get("count", 5)
        k = q * layer.get("fill", .5) / 2
        for j in range(int(h / q) + 2):
            for i in range(-1, int(w / q) + 2):
                x, y = (i + .5 + .5 * (j % 2)) * q, (j + .5) * q
                d.ellipse((x - k, y - k, x + k, y + k), fill=255)
    elif shape == "gradient":
        a, b = layer.get("from", 1), layer.get("to", -1)  # full color at height 'from', none at 'to'
        col = Image.new("L", (1, h))
        for j in range(h):
            y = 1 - 2 * j / max(1, h - 1)
            col.putpixel((0, j), round(255 * min(1, max(0, (y - b) / ((a - b) or 1)))))
        m = col.resize((w, h))
    elif shape == "text":
        fonts = ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf"]
        f = next((ImageFont.truetype(p, 200) for p in fonts if os.path.exists(p)), None) or ImageFont.load_default(200)
        x0, y0, x1, y1 = d.textbbox((0, 0), layer["text"], font=f)
        t = Image.new("L", (int(x1 - x0) + 8, int(y1 - y0) + 8), 0)
        ImageDraw.Draw(t).text((4 - x0, 4 - y0), layer["text"], font=f, fill=255)
        k = min(sw / t.width, sh / t.height)
        t = t.resize((max(1, round(t.width * k)), max(1, round(t.height * k))), Image.LANCZOS).rotate(-layer.get("rotate", 0), expand=True)
        m.paste(t, (round(cx - t.width / 2), round(cy - t.height / 2)))
    elif shape == "image":
        t = Image.open(os.path.join(lib.ROOT, layer["file"])).convert("RGBA")
        k = min(sw / t.width, sh / t.height)
        t = t.resize((max(1, round(t.width * k)), max(1, round(t.height * k))), Image.LANCZOS).rotate(-layer.get("rotate", 0), expand=True)
        out = Image.new("RGBA", (w, h))
        out.paste(t, (round(cx - t.width / 2), round(cy - t.height / 2)))
        return out
    elif shape == "splash":
        for _ in range(layer.get("count", 5)):
            x, y, k = r.uniform(0, w), r.uniform(0, h), r.uniform(.4, 1) * layer.get("grain", .25) * min(w, h)
            pts = [(x + k * q * math.cos(a), y + k * q * math.sin(a)) for a, q in ((i * math.tau / 14, r.uniform(.55, 1)) for i in range(14))]
            d.polygon(pts, fill=255)
            for _ in range(4):
                a, q, z = r.uniform(0, math.tau), r.uniform(1.1, 1.8) * k, r.uniform(.06, .2) * k
                d.ellipse((x + q * math.cos(a) - z, y + q * math.sin(a) - z, x + q * math.cos(a) + z, y + q * math.sin(a) + z), fill=255)
    elif shape == "flames":
        n, top = layer.get("count", 4), layer.get("height", .6)
        pts = [(0, h)]
        for i in range(n):
            a, b = i * w / n, (i + 1) * w / n
            k = h - h * top * (1 if i % 2 else .7)
            pts += [(a, h * (1 - top * .25)), (a + (b - a) * .28, h * (1 - top * .5)), (a + (b - a) * .62, k), (a + (b - a) * .72, h * (1 - top * .45))]
        d.polygon(pts + [(w, h * (1 - top * .25)), (w, h)], fill=255)
    elif shape == "cracks":
        for _ in range(layer.get("count", 3)):
            todo = [(r.uniform(.1, .9) * w, r.choice([0, h]) if h > w else r.uniform(0, h), r.uniform(0, math.tau), thick, 7)]
            while todo:
                x, y, a, k, left = todo.pop()
                if left <= 0 or k < 1:
                    continue
                a += r.uniform(-.8, .8)
                q = r.uniform(.08, .18) * max(w, h)
                x2, y2 = x + q * math.cos(a), y + q * math.sin(a)
                trail([(x, y), (x2, y2)], k)
                todo.append((x2, y2, a, k * .85, left - 1))
                if r.random() < .45:
                    todo.append((x2, y2, a + r.choice([-1, 1]), k * .6, left - 2))
    elif shape == "camo":
        q = max(2, round(layer.get("count", 5)))
        g = Image.new("L", (q, max(2, round(q * h / w))))
        g.putdata([r.randrange(256) for _ in range(g.width * g.height)])
        m = g.resize((w, h), Image.BICUBIC).point(lambda v: 255 if v > 255 * (1 - layer.get("fill", .4)) else 0)
    elif shape == "scales":
        q = w / layer.get("count", 6)
        for j in range(int(h / (q * .6)) + 3):
            for i in range(-1, int(w / q) + 2):
                x, y = (i + .5 * (j % 2)) * q, (j - 1) * q * .6
                d.arc((x, y - q * .5, x + q, y + q * .5), 0, 180, fill=255, width=round(max(1, thick * .5)))
    else:
        sys.exit("STOP: unknown shape '{}'. Use: {}".format(shape, ", ".join(SHAPES)))
    return m


# where cloth creases: region -> (height 0-1 from the bottom, how many, spread, slope)
CREASES = {"torso": ((.12, 5, .1, .1), (.42, 3, .12, .35), (.8, 4, .1, .7)), "arms": ((.93, 2, .04, .3), (.55, 6, .1, .25), (.26, 5, .06, .12)),
           "legs": ((.94, 3, .04, .3), (.55, 6, .09, .2), (.2, 6, .06, .1))}


def folds(region, w, h, seed):
    """Light and shade of worn cloth on one side: creases gather at the joints, each a dark line with a light ridge beside it."""
    r, dark, light = random.Random(seed), Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    a, b = ImageDraw.Draw(dark), ImageDraw.Draw(light)
    for y0, n, spread, slope in CREASES[region]:
        for i in range(n):
            s = r.choice((-1, 1))  # which edge it starts from
            x, y = (0 if s > 0 else w) + s * r.uniform(-.05, .25) * w, h * (1 - y0 + r.uniform(-spread, spread))
            long, fall, sag, k = r.uniform(.3, .75) * w, r.uniform(-.2, 1) * slope * w, r.uniform(.02, .09) * w, r.uniform(.018, .036) * w
            pts = [(x + s * long * t, y + fall * t + sag * math.sin(math.pi * t)) for t in (j / 14 for j in range(15))]
            for j, (p, q) in enumerate(zip(pts, pts[1:])):
                wide = max(1, k * math.sin(math.pi * (j + .7) / 14.6))
                a.line((p, q), fill=round(150 + 105 * r.random()), width=round(wide * 1.5))
                b.line(((p[0], p[1] - wide * 1.7), (q[0], q[1] - wide * 1.7)), fill=200, width=round(wide * 1.4))
    d, g = (np.asarray(m.filter(ImageFilter.GaussianBlur(w * .011)), float) / 255 for m in (dark, light))
    soft = np.asarray(dark.filter(ImageFilter.GaussianBlur(w * .05)), float) / 255
    y, x = np.linspace(0, 1, h)[:, None], np.abs(np.linspace(-1, 1, w))[None]
    edge = .1 * x ** 5 + .1 * np.exp(-y / .05) + .12 * np.exp(-(1 - y) / .05)  # darker at corners, under the arm and at the hem
    r = np.random.default_rng(len(region))
    weave = r.normal(size=(h, w)) * .014 + np.repeat(r.normal(size=(h, 1)), w, 1) * .008 + np.repeat(r.normal(size=(1, w)), h, 0) * .008
    return np.clip(1.03 - .3 * d - .32 * soft + .17 * g - edge + weave, .45, 1.25)


def wear(art, base):
    """Shade everything on the body that is not bare skin like cloth."""
    skin = np.array([int(base[i:i + 2], 16) for i in (1, 3, 5)], float)
    for region in CREASES:
        for group in REGIONS[region]:
            for side in ROUND:
                ps = [SPOT[g, side] for g in group]
                u, v, s = [min(p["u"][0] for p in ps), max(p["u"][1] for p in ps)], [min(p["v"][0] for p in ps), max(p["v"][1] for p in ps)], ps[0]["ppu"]
                shade = folds(region, round((u[1] - u[0]) * s), round((v[1] - v[0]) * s), group[0] + side)
                for p in ps:
                    x, y = round((p["u"][0] - u[0]) * s), round((v[1] - p["v"][1]) * s)
                    a = np.asarray(art[p["part"], side], float)
                    k = np.pad(shade, ((0, 4), (0, 4)), "edge")[y:y + p["h"], x:x + p["w"], None]
                    cloth = np.clip((np.abs(a - skin).max(2, keepdims=True) - 6) / 12, 0, 1)
                    k = 1 + (k - 1) * cloth
                    out = np.where(k < 1, a * k, a + (np.maximum(a, 60) * (k - 1)))  # black cloth still shows its ridges
                    art[p["part"], side] = Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def paint(layers, base, cloth=True):
    W, H = LAYOUT["size"]
    pad, big = LAYOUT["pad"], 2  # drawn at twice the size, then shrunk, for smooth edges
    art = {k: Image.new("RGB", (p["w"], p["h"]), base) for k, p in SPOT.items()}
    for n, layer in enumerate(layers):
        sides = layer.get("side", "all")
        sides = [x for q in ([sides] if isinstance(sides, str) else sides) for x in {"all": (*ROUND, "top", "bottom"), "around": ROUND}.get(q, (q,))]
        if set(sides) - {*ROUND, "top", "bottom", "outer", "inner"}:
            sys.exit("STOP: unknown side in paint layer {}. Use: all, around, front, back, left, right, top, bottom, outer, inner".format(layer))
        for k, group in enumerate(find(layer["on"])):
            left = group[0].startswith("Left")
            for side in ({"outer": "left" if left else "right", "inner": "right" if left else "left"}.get(x, x) for x in sides):
                ps = [SPOT[g, side] for g in group]
                if side in ("top", "bottom") and len(ps) > 1:
                    boxes = [([p], p["u"], p["v"]) for p in ps]  # each part has its own top
                else:
                    boxes = [(ps, [min(p["u"][0] for p in ps), max(p["u"][1] for p in ps)], [min(p["v"][0] for p in ps), max(p["v"][1] for p in ps)])]
                for ps, u, v in boxes:
                    s = ps[0]["ppu"]
                    w, h = round((u[1] - u[0]) * s), round((v[1] - v[0]) * s)
                    m = stamp(layer, w * big, h * big, "{}{}{}".format(layer.get("seed", n), side, k)).resize((w, h), Image.LANCZOS)
                    if left and layer.get("mirror", True) and layer.get("shape") not in ("text", "image"):
                        m = m.transpose(Image.FLIP_LEFT_RIGHT)  # the left limb mirrors the right one
                    if layer.get("both"):  # also draw it flipped, for pairs on one side
                        m = ImageChops.lighter(m, m.transpose(Image.FLIP_LEFT_RIGHT))
                    for p in ps:
                        x, y = round((p["u"][0] - u[0]) * s), round((v[1] - p["v"][1]) * s)
                        cut = m.crop((x, y, x + p["w"], y + p["h"]))
                        ink = cut if cut.mode == "RGBA" else Image.new("RGB", cut.size, layer["color"])
                        mask = cut.getchannel("A") if cut.mode == "RGBA" else cut
                        art[p["part"], side].paste(ink.convert("RGB"), (0, 0), mask.point(lambda a: round(a * layer.get("opacity", 1))))
    if cloth:
        wear(art, base)
    sheet = Image.new("RGB", (W, H), base)
    for k, p in SPOT.items():
        a, x, y = art[k], p["x"], p["y"]
        # run the edge colors into the gap so no base color shows at the seams
        for box, to in (((0, 0, 1, p["h"]), (x - pad, y, pad, p["h"])), ((p["w"] - 1, 0, p["w"], p["h"]), (x + p["w"], y, pad, p["h"])),
                        ((0, 0, p["w"], 1), (x, y - pad, p["w"], pad)), ((0, p["h"] - 1, p["w"], p["h"]), (x, y + p["h"], p["w"], pad))):
            sheet.paste(a.crop(box).resize(to[2:]), to[:2])
        sheet.paste(a, (x, y))
    return sheet


def build(spec):
    """Texture file for a resolved character; painted only when its layers changed."""
    with open(os.path.abspath(__file__), "rb") as f:
        code = f.read()
    files = [open(os.path.join(lib.ROOT, x["file"]), "rb").read() for x in spec["paint"] if x.get("shape") == "image"]
    tag = hashlib.sha256(code + b"".join(files) + json.dumps([LAYOUT, spec["paint"], spec["skin"], spec.get("cloth", True)], sort_keys=True).encode()).hexdigest()[:14]
    path = os.path.join(lib.ROOT, ".cache", "skins", tag + ".png")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        paint(spec["paint"], spec["skin"], spec.get("cloth", True)).save("{}.{}".format(path, os.getpid()), "PNG", compress_level=3)
        os.replace("{}.{}".format(path, os.getpid()), path)  # own name: two previews may paint the same skin at once
    return path


if __name__ == "__main__":
    for who in sys.argv[1:] or sys.exit(__doc__):
        print(who, build(lib.resolve(who)))
