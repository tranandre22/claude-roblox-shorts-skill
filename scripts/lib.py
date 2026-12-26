"""Reads the library (cast, outfits, faces, skins) and works out one character's full description. Shared by make, paint and preview."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIG = os.path.join(ROOT, "library", "rig", "r15.blend")


# eye shapes a character can have ("look" in cast.json): half width, half height, share that is black, roundness, outer-corner lift, wing, lashes, extra lid
LOOKS = {"sharp": dict(w=.185, h=.088, iris=.6, round=0, slant=.1, wing=1, lash=0, lid=.03),
         "soft": dict(w=.18, h=.115, iris=.64, round=.12, slant=.02, wing=.7, lash=0, lid=0),
         "glam": dict(w=.19, h=.105, iris=.58, round=0, slant=.12, wing=1.2, lash=1, lid=.02),
         "sweet": dict(w=.18, h=.122, iris=.64, round=.12, slant=.03, wing=.8, lash=.7, lid=0),
         "tired": dict(w=.185, h=.085, iris=.6, round=0, slant=.02, wing=.9, lash=0, lid=.17),
         "plain": dict(w=.155, h=.078, iris=.66, round=.1, slant=0, wing=.5, lash=0, lid=0)}


def read(*path):
    with open(os.path.join(ROOT, "library", *path)) as f:
        return json.load(f)


def cast():
    return read("characters", "cast.json")


def outfits():
    return read("outfits", "outfits.json")


def pictures():
    return list(read("faces", "art", "faces.json")["faces"])


def faces():
    return read("faces", "faces.json")


def acts():
    """Names of every act in people.py."""
    with open(os.path.join(ROOT, "scripts", "people.py")) as f:
        return re.findall(r"\w+", f.read().split("for f in (", 1)[1].split(")}", 1)[0])


def props():
    """Names of every prop in sets.py."""
    with open(os.path.join(ROOT, "scripts", "sets.py")) as f:
        return re.findall(r'"(\w+)": ', f.read().split("PROPS = {", 1)[1].split("}", 1)[0]) + ["sparks"]


def sculpted():
    """Names of the finished hair models: every library/hair/build_<name>.py."""
    return sorted(f[6:-3] for f in os.listdir(os.path.join(ROOT, "library", "hair")) if f.startswith("build_") and f.endswith(".py"))


def hairs():
    """Names of every hair style: the ones in hair.py and the models in library/hair/."""
    with open(os.path.join(ROOT, "scripts", "hair.py")) as f:
        return re.findall(r"\w+", f.read().split("STYLES = {f.__name__: f for f in (", 1)[1].split(")}", 1)[0]) + sculpted()


def fill(x, colors):
    """Swap color names such as $main for this character's colors."""
    if isinstance(x, str):
        return colors.get(x[1:], "#FF00FF") if x.startswith("$") else x
    if isinstance(x, list):
        return [fill(i, colors) for i in x]
    if isinstance(x, dict):
        return {k: fill(v, colors) for k, v in x.items()}
    return x


def resolve(name, cfg=None):
    """Cast entry + outfit + skin + this shot's changes, as one flat description."""
    cfg = cfg or {}
    who = dict(cast()[name.split("#")[0]])
    if "outfit" in cfg:  # a costume change starts from the outfit's own colors
        who["outfit"], who["colors"] = cfg["outfit"], cfg.get("colors", {})
    elif "colors" in cfg:
        who["colors"] = {**who.get("colors", {}), **cfg["colors"]}
    who["hair"] = cfg.get("hair", who.get("hair", ["short", "#2A1A12"]))
    if who["hair"][0] not in hairs():
        raise SystemExit("STOP: {}: unknown hair style '{}'. Use: {}".format(name, who["hair"][0], ", ".join(hairs())))
    look = who.get("look", "sharp")
    if isinstance(look, str) and look not in LOOKS:
        raise SystemExit("STOP: {}: unknown look '{}'. Use: {}".format(name, look, ", ".join(LOOKS)))
    look = LOOKS[look] if isinstance(look, str) else {**LOOKS["sharp"], **look}
    fit = outfits()[who["outfit"]]
    colors = {**fit["colors"], **who.get("colors", {}), "skin": who["skin"], "hair": who["hair"][1]}
    paint = list(fit.get("paint", []))
    for skin in ([who["body"]] if who.get("body") else []) + ([cfg["body"]] if isinstance(cfg.get("body"), str) else cfg.get("body", [])):
        paint += read("skins", skin + ".json")["paint"]
    paint += who.get("paint", [])
    mine = {p[0] for p in cfg.get("extras", [])}  # a piece named in the shot replaces the character's own one
    pieces = fit.get("pieces", []) + [p for p in who.get("extras", []) if p[0] not in mine] + cfg.get("extras", [])
    without = set(cfg.get("without", [])) | ({"scarf"} if cfg.get("scarf") is False else set())
    if cfg.get("scarf") and not any(p[0] == "scarf" for p in pieces):
        pieces.append(["scarf", {}])
    pieces = [p for p in pieces if p[0] not in without]
    return {"skin": who["skin"], "cloth": who["outfit"] != "bare", "hair": who["hair"],
            "size": who.get("size", 1), "head": who.get("head", 1.3), "arms": who.get("arms", .7), "look": look,
            "eyes": who.get("eyes"), "paint": fill(paint, colors), "pieces": fill(pieces, colors)}


# older face names, kept so earlier plans still work
OLD = {"smile": ("happy", {}), "side": ("suspicious", {"gaze": [.05, 0]}), "closed": ("calm", {"open": 0}), "sneeze": ("sad", {"open": 0})}


def face_steps(cfg, eyes=None):
    """[[picture or face numbers, when 0-1], ...] for one actor in one shot. `eyes` = the character's picture set (cast.json), none = drawn from numbers.
    `gaze` [right, up] moves the eyes; `eyes`: "shut" closes them."""
    book, steps = faces(), [[cfg.get("face", "calm"), 0]]
    then = cfg.get("then", [])
    steps += [list(x) for x in ([then] if then and isinstance(then[0], str) else then)]
    out = []
    for name, when in steps:
        if name in ("closed", "sneeze"):
            name = "asleep" if eyes else name
        if eyes and "/" not in name:
            name = eyes + "/" + {"side": "suspicious"}.get(name, name)
        if "/" in name:  # a finished picture, such as "dark/smug"
            pic = os.path.join(ROOT, "library", "faces", "art", "faces", name + ".png")
            if cfg.get("eyes") == "shut" and not out:
                pic = pic[:-4] + "~blink.png"
            if not os.path.exists(pic):
                have = sorted(f[:-4] for f in os.listdir(os.path.dirname(pic)) if "~" not in f) if os.path.isdir(os.path.dirname(pic)) else []
                raise SystemExit("STOP: no face picture '{}'. Use: {}".format(name, ", ".join(have) or "run scripts/pictures.py"))
            out.append([{"picture": pic}, when])
            continue
        base, extra = OLD.get(name, (name, {}))
        if base not in book:
            raise SystemExit("STOP: unknown face '{}'. Use: {}".format(name, ", ".join(book)))
        p = {**{k: v for k, v in book[base].items() if k != "note"}, **extra}
        if cfg.get("gaze"):
            p["gaze"] = [a * .05 for a in cfg["gaze"]]
        if cfg.get("eyes") == "shut" and not out:  # they open with the next face
            p["open"] = 0
        out.append([p, when])
    return out
