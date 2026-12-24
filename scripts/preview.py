#!/usr/bin/env python3
"""See library characters without making a video. Pictures go to projects/preview/.

  .venv/bin/python scripts/preview.py hero mayor       each one from the front, side and back
  .venv/bin/python scripts/preview.py --cast           everyone in the cast, front view
  .venv/bin/python scripts/preview.py --portraits [hero mayor happy angry]   close-ups of the named (or all) characters and faces
  .venv/bin/python scripts/preview.py --faces hero     all faces on one character
  .venv/bin/python scripts/preview.py --acts hero [run jump]   three moments of each act (default: every act)
  .venv/bin/python scripts/preview.py --skins hero     every painted skin on one character
  .venv/bin/python scripts/preview.py --hair hero [messy bob]   hair styles from the front, side and back
  .venv/bin/python scripts/preview.py --outfits hero [street grunge]   outfits on one character (default: every one)
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import lib
import make
import paint

OUT = os.path.join(lib.ROOT, "projects", "preview")


def person(name, **cfg):
    spec = lib.resolve(name, cfg)
    return {**cfg, "spec": spec, "skin": paint.build(spec), "faces": lib.face_steps(cfg, spec["eyes"])}


def shoot(items, size, name, columns):
    """items: [label, character, settings, camera, times]"""
    os.makedirs(OUT, exist_ok=True)
    jobs = [{"name": who, "cfg": person(who, **cfg), "cam": cam, "times": times, "out": os.path.join(OUT, "_{}_{}_".format(name, i))}
            for i, (_, who, cfg, cam, times) in enumerate(items)]
    n, procs = min(3, len(jobs)), []
    for k in range(n):
        path = os.path.join(OUT, "_{}_job{}.json".format(name, k))
        with open(path, "w") as f:
            json.dump({"size": size, "samples": 12, "studio": jobs[k::n]}, f)
        log = open(path + ".log", "w")
        procs.append((subprocess.Popen(make.blender(path), stdout=log, stderr=log), log.name))
    for p, log in procs:
        if p.wait():
            sys.exit("STOP: preview failed\n" + open(log).read()[-2500:])
    tiles = [(label, Image.open("{}{}.jpg".format(j["out"], k)).copy()) for (label, *_), j in zip(items, jobs) for k in range(len(j["times"]))]
    w, h = size
    rows = -(-len(tiles) // columns)
    sheet = Image.new("RGB", (columns * w, rows * h))
    font = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    font = ImageFont.truetype(font, 20) if os.path.exists(font) else ImageFont.load_default(20)
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(tiles):
        x, y = i % columns * w, i // columns * h
        sheet.paste(im, (x, y))
        d.text((x + 8, y + 6), label, font=font, fill="white", stroke_width=3, stroke_fill="black")
    out = os.path.join(OUT, name + ".jpg")
    sheet.save(out, quality=90)
    for f in os.listdir(OUT):
        if f.startswith("_{}_".format(name)):
            os.remove(os.path.join(OUT, f))
    print(out)


def main(args):
    if not args:
        sys.exit(__doc__)
    full, half = {"size": "full", "height": 2.75, "z": 1.0}, {"size": "close", "height": .95}
    who = next((a for a in args if a in lib.cast()), "hero")
    if args[0] == "--faces":
        shoot([[f, who, {"face": f}, dict(half, angle=12), [.4]] for f in lib.pictures()], [300, 300], "faces_" + who, 5)
    elif args[0] == "--acts":
        names = [a for a in args[1:] if a != who] or lib.acts()
        shoot([[a, who, {"act": a}, dict(full, height=3.6, z=1.15, angle=32), [.12, .36, .7]] for a in names], [230, 300], "acts_" + who, 9)
    elif args[0] == "--outfits":
        shoot([[o, who, {"outfit": o, "without": ["scarf"]}, dict(full, angle=28), [.3]] for o in [a for a in args[1:] if a in lib.outfits()] or lib.outfits()], [300, 420], "outfits_" + who, 6)
    elif args[0] == "--skins":
        names = sorted(f[:-5] for f in os.listdir(os.path.join(lib.ROOT, "library", "skins")) if f.endswith(".json"))
        shoot([[n, who, {"body": n, "without": ["scarf"], **({"outfit": "bare"} if n in ("stone", "ember", "frost", "robot") else {})}, dict(full, angle=24), [.3]]
               for n in names], [300, 420], "skins_" + who, 4)
    elif args[0] == "--hair":
        base = lib.cast()[who]["hair"]
        shoot([["{} {}".format(x, v), who, {"hair": [x, *base[1:]], "without": ["scarf"]}, dict(half, height=1.75, angle=g), [.3]] for x in [a for a in args[1:] if a in lib.hairs()] or lib.hairs() for v, g in (("", 14), ("", 65), ("", 180))],
              [330, 380], "hair_" + who, 6)
    elif args[0] == "--portraits":
        names = [a for a in args[1:] if a in lib.cast()] or list(lib.cast())
        moods = [a for a in args[1:] if a in lib.pictures() or "/" in a] or ["calm"]
        shoot([[c + " " + f, c, {"face": f}, dict(half, height=.95 * lib.resolve(c)["size"] ** .5, angle=16 if i % 2 else -16), [.3]] for c in names for i, f in enumerate(moods)],
              [400, 400], "portraits", 4 if len(moods) == 1 else len(moods))
    elif args[0] == "--cast":
        shoot([[c, c, {"face": "calm"}, dict(full, height=2.75 * max(1, lib.resolve(c)["size"]) ** 1.6, z=1.1, angle=20), [.3]] for c in lib.cast()], [300, 420], "cast", 6)
    else:
        for a in args:
            if a not in lib.cast():
                sys.exit("STOP: no character called '{}' in cast.json".format(a))
        shoot([["{} {}".format(a, v), a, {}, dict(full, height=2.75 * max(1, lib.resolve(a)["size"]) ** 1.6, z=1.1, angle=g), [.3]] for a in args for v, g in (("front", 0), ("three-quarter", 40), ("side", 90), ("back", 180))],
              [300, 420], "_".join(args[:4]), 4)


if __name__ == "__main__":
    main(sys.argv[1:])
