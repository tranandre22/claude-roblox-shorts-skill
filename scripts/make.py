#!/usr/bin/env python3
"""Turn projects/<name>/plan.json into a finished Short.

  .venv/bin/python scripts/make.py projects/<name> --check   story and timing report only (needs the voice)
  .venv/bin/python scripts/make.py projects/<name> --draft   small stills of every shot -> draft.jpg
  .venv/bin/python scripts/make.py projects/<name>           full render -> <name>.mp4
  .venv/bin/python scripts/make.py projects/<name> --open 8  open one shot in the Blender app (number from 0, or words from it)

Only new or changed shots are rendered again. Voice takes are cached, so they cost credits once.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time

import imageio_ffmpeg
import numpy as np

import lib
import paint
import voice

ROOT, FPS, RATE = voice.ROOT, 30, 48000
FF = imageio_ffmpeg.get_ffmpeg_exe()
PARTS = ["hook", "exposition", "rising", "climax", "resolution"]
BLENDER = next((p for p in (os.environ.get("BLENDER", ""), shutil.which("blender") or "",
                            "/Applications/Blender.app/Contents/MacOS/Blender") if p and os.path.exists(p)), None)


def blender(job):
    if not BLENDER:
        die("Blender not found")
    if not os.path.exists(lib.RIG):
        die("the character rig is missing; see setup/import_rig.py")
    return [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(ROOT, "scripts/stage.py"), "--", job]


def die(msg):
    sys.exit("STOP: " + msg)


def spoken(text):
    return [w for w in re.sub(r"\[[^\]]*\]", " ", text).split()]


def dress(plan):
    """`looks`: how a character looks in this whole video. A shot can still say otherwise."""
    looks = plan.get("looks", {})
    seen = {who for s in plan["shots"] for who in s.get("cast", {})}
    for who in looks:
        if who not in seen:
            die("looks: '{}' is in no shot".format(who))
    for s in plan["shots"]:
        s["cast"] = {who: {**looks.get(who, {}), **cfg} for who, cfg in s.get("cast", {}).items()}


def furnish(plan):
    """`props` at the top of a plan names things used in several shots; a shot lists the name, or {"use": name, ...changes}."""
    book = plan.get("props", {})
    for i, s in enumerate(plan["shots"]):
        out = []
        for p in s.get("props", []):
            p = {"use": p} if isinstance(p, str) else p
            if p.get("use", "") not in ["", *book]:
                die("shot {}: no prop named '{}'. Named: {}".format(i, p["use"], ", ".join(book)))
            out.append({**book.get(p.get("use"), {}), **{k: v for k, v in p.items() if k != "use"}})
            if out[-1].get("kind") not in lib.props():
                die("shot {}: unknown prop '{}'. Use: {}".format(i, out[-1].get("kind"), ", ".join(lib.props())))
        if out:
            s["props"] = json.loads(json.dumps(out))


def speech(plan):
    """Which words of each shot are inside quotes, and who says them: a character with "talk": true (or [1], [2, 3]: which quotes of the shot).
    A quote nobody in the picture says (a letter, a shout from the dark) needs "offscreen": true on the shot."""
    inside = False
    for i, s in enumerate(plan["shots"]):
        quotes, k = [], 0
        for w in [x.replace("\u201c", '"').replace("\u201d", '"') for x in spoken(s["say"])]:
            said = inside or '"' in w
            if w.strip("*").startswith('"') and not inside:
                quotes.append([])
                inside = True
                w = w.strip("*")[1:]
            elif inside and not quotes:
                quotes.append([])
            if said and bare(w):
                quotes[-1].append(k)
            if '"' in w:
                inside = False
            k += 1
        s["quotes"] = quotes
        who = {q: [n for n, c in s.get("cast", {}).items() if c.get("talk") and (c["talk"] is True or q + 1 in c["talk"])] for q in range(len(quotes))}
        for q, names in who.items():
            if len(names) != 1 and not s.get("offscreen"):
                die("shot {}: {} says \"{}\". Give the one who says it \"talk\": true, or the shot \"offscreen\": true".format(
                    i, "nobody" if not names else " and ".join(names), " ".join(spoken(s["say"])[j] for j in quotes[q]).strip('"')))
        for n, c in s.get("cast", {}).items():
            if c.get("talk") and not any(n in x for x in who.values()):
                die("shot {}: {} has \"talk\" but says nothing in quotes; mouths move only on spoken dialogue, never under the narrator".format(i, n))
        s["says"] = {q: names[0] for q, names in who.items() if names}


def stay(plan, words):
    """After the timing is known: when each mouth moves, and that the camera stays with whoever is speaking."""
    k = 0
    for i, s in enumerate(plan["shots"]):
        for q, name in s["says"].items():
            at = [((words[k + j][1] * FPS - s["start"]) / FPS, (words[k + j][2] * FPS - s["start"]) / FPS) for j in s["quotes"][q]]
            joined = []
            for a, b in at:
                if joined and a - joined[-1][1] < .06:
                    joined[-1][1] = round(b, 2)
                else:
                    joined.append([round(a, 2), round(b, 2)])
            s["cast"][name].setdefault("words", []).extend(joined)
            on = s.get("cam", {}).get("on")
            for x in s.get("cam", {}).get("then", []):
                t, new = x["when"] * s["frames"] / FPS, x.get("on", on)
                if at[0][0] - .2 < t < at[-1][1] - .15 and new != on and new != name and (on == name or isinstance(new, str)):
                    die("shot {}: the camera leaves {} for {} while {} is still speaking. Stay on the speaker: change only the size, angle or height".format(i, on, new, name))
                on = new
        k += len(spoken(s["say"]))


def validate(plan):
    speech(plan)
    beats = [s.get("beat") for s in plan["shots"]]
    order = [b for i, b in enumerate(beats) if i == 0 or b != beats[i - 1]]
    if order != PARTS:
        die("story parts must appear once each, in the order {}; found {}".format(PARTS, order))
    for key in ("rule", "twist"):
        if not plan.get(key):
            die("the plan needs a '{}'".format(key))
    if len(plan.get("clues", [])) < 2:
        die("plant at least 2 clues for the twist")
    cast, fits = lib.cast(), lib.outfits()
    for i, s in enumerate(plan["shots"]):
        if not spoken(s.get("say", "")):
            die("shot {} has no words".format(i))
        for who, cfg in s.get("cast", {}).items():
            if who.split("#")[0] not in cast:
                die("shot {}: unknown character '{}'".format(i, who))
            if cfg.get("outfit", cast[who.split("#")[0]]["outfit"]) not in fits:
                die("shot {}: unknown outfit '{}'. Use: {}".format(i, cfg["outfit"], ", ".join(fits)))
            then = cfg.get("then_act", [])
            then = [then] if then and isinstance(then[0], str) else then
            for a in [cfg.get("act", "idle")] + [x[0] for x in then]:
                if a not in lib.acts():
                    die("shot {}: unknown act '{}'. Use: {}".format(i, a, ", ".join(lib.acts())))
            lib.face_steps(cfg, cast[who.split("#")[0]].get("eyes"))
        for x, key in cues(s):
            if isinstance(x.get(key) if isinstance(x, dict) else x[key], str):
                cue_index(s, x[key])
            elif not 0 <= (x.get(key, -1) if isinstance(x, dict) else x[key]) <= 1:
                die("shot {}: a moment must be 0-1 or a spoken word such as \"@door\": {}".format(i, x))
        for step in [s.get("cam", {}), *s.get("cam", {}).get("then", [])]:
            if isinstance(step.get("on"), str) and step["on"] not in s.get("cast", {}):
                die("shot {}: the camera looks at '{}', who is not in this shot".format(i, step["on"]))
            for key, known in (("size", ("huge", "wide", "full", "medium", "close", "extreme")), ("move", ("push", "pull", "orbit", "slide", "rise", "still"))):
                if step.get(key, known[0]) not in known:
                    die("shot {}: unknown camera {} '{}'. Use: {}".format(i, key, step[key], ", ".join(known)))
            if isinstance(step.get("how", "whip"), str) and step.get("how", "whip") not in ("whip", "glide"):
                die("shot {}: camera 'how' is whip, glide or a number of seconds".format(i))
        for name, *_ in s.get("sfx", []):
            if not os.path.exists(sound(name)):
                die("shot {}: sound '{}' is not in the library; add it with sfx.py".format(i, name))


def originality(plan):
    """The recorded search for similar stories: returns what is wrong with it, or None."""
    o = plan.get("originality") or {}
    if not o:
        return "no originality check in the plan"
    if o.get("for") != plan["rule"]:
        return "the rule changed after the originality check"
    if len(o.get("searches", [])) < 4 or not o.get("closest"):
        return "the originality check needs 4 or more searches and the closest matches found"
    if o.get("verdict") != "clear":
        return "the originality check says this story is '{}'".format(o.get("verdict"))
    return None


def sound(name):
    return os.path.join(ROOT, "library", "sounds", name + ".mp3")


def timeline(plan, folder):
    text = " ".join(s["say"] for s in plan["shots"]).replace("*", "")
    info = voice.make(text, os.path.join(folder, "voice"), **plan.get("voice", {}))
    timed = json.load(open(os.path.join(folder, "voice.words.json")))
    words, inside = [], False
    for w, a, b in timed:
        inside = inside or w.startswith("[")
        if not inside:
            words.append([w, a, b])
        if "]" in w:
            inside = False
    marked = [w for s in plan["shots"] for w in spoken(s["say"])]
    if len(marked) != len(words):
        die("voice returned {} words, plan has {}".format(len(words), len(marked)))
    total, k, cuts = words[-1][2] + plan.get("tail", .8), 0, []
    for s in plan["shots"]:
        cuts.append(0 if k == 0 else round((words[k][1] - .04) * FPS))
        k += len(spoken(s["say"]))
    ends = cuts[1:] + [round(total * FPS)]
    for s, a, b in zip(plan["shots"], cuts, ends):
        if b - a < 6:
            die("shot '{}' lasts under 0.2 s; give it more words".format(s["say"]))
        s["start"], s["frames"] = a, b - a
    k = 0
    for s in plan["shots"]:  # "@word" becomes that word's place in the shot
        for x, key in cues(s):
            if isinstance(x[key], str):
                x[key] = round(max(0, min(.98, ((words[k + cue_index(s, x[key])][1] - (.15 if key == "when" else 0)) * FPS - s["start"]) / s["frames"])), 4)  # the camera sets off early, to land on the word
        for i, f in enumerate(s.get("fx", [])):  # an effect with a moment: "noclock:@word"
            if ":@" in f:
                name, cue = f.split(":")
                s["fx"][i] = "{}:{:.4f}".format(name, ((words[k + cue_index(s, cue)][1]) * FPS - s["start"]) / s["frames"])
        k += len(spoken(s["say"]))
    if "says" not in plan["shots"][0]:
        speech(plan)
    stay(plan, words)
    return info, [[w[0], w[1], w[2], "*" in m] for w, m in zip(words, marked)], ends[-1]


def cues(shot):
    """Every place in a shot that holds a moment, as (list or dict, key)."""
    for cfg in shot.get("cast", {}).values():
        for key in ("then", "then_act"):
            steps = cfg.get(key, [])
            for x in [steps] if steps and isinstance(steps[0], str) else steps:
                yield x, 1
        for key in ("vanish", "appear"):
            if key in cfg:
                yield cfg, key
        for x in cfg.get("lift", []):
            yield x, 0
        for p in cfg.get("extras", []):
            for key in ("tug", "sneeze"):
                if len(p) > 1 and key in p[1]:
                    yield p[1], key
        if "spin" in cfg:
            yield cfg["spin"], 1
            yield cfg["spin"], 2
    for x in shot.get("cam", {}).get("then", []):
        yield x, "when"
    for x in shot.get("props", []):
        for y in (x, x.get("fly", {})):
            for key in ("new", "wash", "when", "appear", "vanish", "drop", "out", "pop", "wiggle", "sneeze", "open", "bump"):
                if key in y and not isinstance(y[key], bool):
                    yield y, key
        for y in x.get("path", []):
            yield y, 0
    for x in shot.get("sfx", []):
        yield x, 1



def bare(w):
    return re.sub(r"\W", "", w.replace("’", "'")).lower()


def cue_index(shot, cue):
    """"@door" = the first time "door" is said in this shot, "@door#2" the second."""
    word, _, nth = cue[1:].partition("#")
    hits = [i for i, w in enumerate(spoken(shot["say"])) if bare(w) == bare(word)]
    if len(hits) < int(nth or 1):
        die("the moment '{}' is not a word in: {}".format(cue, shot["say"]))
    return hits[int(nth or 1) - 1]


def report(plan, words, total, info):
    lens = [s["frames"] / FPS for s in plan["shots"]]
    text = " ".join(s["say"] for s in plan["shots"]).replace("*", "")
    sent = [len(x.split()) for x in re.split(r"[.?!]+\s", text) if x.strip()]
    secs = total / FPS
    print("length {:.1f} s | {} shots, median {:.2f} s, longest {:.2f} s | {:.0f} cuts/min (studied: 30-55)".format(
        secs, len(lens), statistics.median(lens), max(lens), (len(lens) - 1) / secs * 60))
    print("{} words, {} wpm (studied: 258-283) | sentences: median {} words, longest {} | credits used {}".format(
        len(words), info["wpm"], statistics.median(sent), max(sent), info["credits"]))
    for part in PARTS:
        ss = [s for s in plan["shots"] if s["beat"] == part]
        print("  {:<11}{:>4.0f}% -{:>4.0f}%".format(part, ss[0]["start"] / total * 100, (ss[-1]["start"] + ss[-1]["frames"]) / total * 100))
    first = plan["shots"][0]
    if min([lens[0]] + [x["when"] * lens[0] for x in first.get("cam", {}).get("then", [])]) > 2.5:
        print("  note: the picture first changes after 2.5 s")
    # a new framing keeps the eye busy like a cut does, so what counts is the time between cuts or moves
    marks = sorted([s["start"] / FPS for s in plan["shots"]] + [s["start"] / FPS + x["when"] * s["frames"] / FPS for s in plan["shots"] for x in s.get("cam", {}).get("then", [])] + [secs])
    gaps = [b - a for a, b in zip(marks, marks[1:])]
    print("cuts and camera moves: {:.0f}/min, longest hold {:.2f} s (studied: 14 cuts + 30 moves a minute)".format((len(marks) - 2) / secs * 60, max(gaps)))
    if max(gaps) > 4:
        print("  note: nothing changes for over 4 s; add a camera move or a cut")


def scene(shot):
    """What Blender needs for one shot, with every character written out in full."""
    spec = {k: v for k, v in shot.items() if k in ("light", "place", "cast", "cam", "fx", "props", "frames", "clock")}
    spec["cast"] = {}
    for who, cfg in shot.get("cast", {}).items():
        full = lib.resolve(who, cfg)
        spec["cast"][who] = {**cfg, "spec": full, "skin": paint.build(full), "faces": lib.face_steps(cfg, full["eyes"])}
    return spec


def render(plan, folder, size, samples, draft, redo=None):
    code = b"".join(open(os.path.join(ROOT, "scripts", p), "rb").read() for p in ("stage.py", "people.py", "face.py", "hair.py", "wardrobe.py", "shapes.py", "sets.py"))
    code += b"".join(open(x, "rb").read() for x in sorted(glob.glob(os.path.join(ROOT, "library", "hair", "*.py"))))
    jobs, memo = [], os.path.join(folder, "frames", "last.json")
    last = json.load(open(memo)) if os.path.exists(memo) else {}
    for i, s in enumerate(plan["shots"]):
        spec = scene(s)
        tag = hashlib.sha256(code + json.dumps([spec, size, samples, draft], sort_keys=True).encode()).hexdigest()[:12]
        s["dir"] = os.path.join(os.path.abspath(folder), "frames", tag)
        bare = {k: s.get(k) for k in ("light", "place", "cast", "cam", "fx", "props", "frames") if k != "props" or k in s}  # the plan alone, without the library
        plain = hashlib.sha256(json.dumps([bare, size, samples, draft], sort_keys=True).encode()).hexdigest()[:12]
        if redo is not None and i not in redo and plain in last:
            s["dir"] = last[plain]  # library changed, but this shot was not listed: keep its frames
        last[plain] = s["dir"]
        spec.update(id=i, dir=s["dir"])
        if draft == "preview":  # every fourth picture of the real movement
            spec["picks"] = s["picks"] = list(range(0, s["frames"], 4))
            done = all(os.path.exists(os.path.join(s["dir"], "{:04d}.jpg".format(p))) for p in spec["picks"])
        elif draft and draft is not True:  # a number: that many evenly spaced frames, to check movement
            spec["picks"] = s["picks"] = sorted({round(k * (s["frames"] - 1) / (draft - 1)) for k in range(draft)})
            done = all(os.path.exists(os.path.join(s["dir"], "{:04d}.jpg".format(p))) for p in spec["picks"])
        elif draft:
            n, stops = s["frames"], s.get("cam", {}).get("then", [])  # one still wherever the camera has settled, and one near the end
            how = {"whip": .4, "glide": 1.1}
            spec["picks"] = sorted({int(n * .15 if not stops or stops[0]["when"] > .3 else 0), int(n * .92),
                                    *(min(n - 1, int(x["when"] * n + how.get(x.get("how", "whip"), x.get("how")) * FPS)) for x in stops)})
            s["picks"] = spec["picks"]
            done = all(os.path.exists(os.path.join(s["dir"], "{:04d}.jpg".format(p))) for p in spec["picks"])
        else:
            done = os.path.exists(os.path.join(s["dir"], "done"))
        if not done:
            jobs.append(spec)
    if not jobs:
        print("all shots already rendered")
        json.dump(last, open(memo, "w"))
        return
    n = min(2, len(jobs))  # the graphics chip is the limit; more than 2 is not faster
    piles = [[] for _ in range(n)]
    for j in sorted(jobs, key=lambda j: -j["frames"]):
        min(piles, key=lambda p: sum(x["frames"] for x in p)).append(j)
    t, procs = time.time(), []
    for k, pile in enumerate(piles):
        path = os.path.join(folder, "job{}.json".format(k))
        json.dump({"size": size, "samples": samples, "shots": pile}, open(path, "w"))
        log = open(os.path.join(folder, "render{}.log".format(k)), "w")
        procs.append((subprocess.Popen(blender(path), stdout=log, stderr=log), log.name))
    failed = [name for p, name in procs if p.wait() != 0]
    if failed:
        print(open(failed[0]).read()[-1500:])
        die("rendering failed, see " + ", ".join(failed))
    json.dump(last, open(memo, "w"))
    frames = sum(len(j.get("picks", range(j["frames"]))) for j in jobs)
    print("rendered {} shots, {} frames in {:.0f} s".format(len(jobs), frames, time.time() - t))


def hands(plan, folder):
    """Builds every shot without rendering, and reports what a viewer would notice: held items (held.py), arms, mouths, speakers, camera moves, crashes (watch.py)."""
    jobs = []
    for i, s in enumerate(plan["shots"]):
        n = s["frames"]
        said = [min(n - 1, round((a + (b - a) * q) * FPS)) for c in s.get("cast", {}).values() for a, b in c.get("words", []) for q in (.2, .8)]
        jobs.append({**scene(s), "id": i, "dir": "", "picks": sorted({round(k * (n - 1) / 7) for k in range(8)} | set(said))})
    if not jobs:
        return []
    procs, t = [], time.time()
    lanes = min(3, len(jobs))
    for k in range(lanes):
        path = os.path.join(folder, "hands{}.json".format(k))
        json.dump({"size": [90, 160], "samples": 1, "check": True, "shots": jobs[k::lanes]}, open(path, "w"))
        procs.append(subprocess.Popen(blender(path), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    text = [p.communicate()[0] for p in procs]
    if any(p.returncode for p in procs):
        die("the held-item check failed:\n" + "\n".join(x[-1200:] for x, p in zip(text, procs) if p.returncode))
    lines = sorted((x for y in text for x in y.splitlines() if x.startswith(("HELD", "WATCH"))), key=lambda x: int(x.split("shot ")[1].split(":")[0]))
    print("\n".join(lines))
    held, seen = sum(x.startswith("HELD") for x in lines), [x for x in lines if x.startswith("WATCH BAD")]
    print("checked {} shots in {:.0f} s: {} held items, {} other problems".format(len(jobs), time.time() - t, held, len(seen)))
    shot = lambda x: plan["shots"][int(x.split("shot ")[1].split(":")[0])]
    return [x for x in lines if x.startswith("HELD BAD") and not shot(x).get("held_ok")] + [x for x in seen if x.split(": ")[1].split()[0].lower() not in shot(x).get("watch_ok", [])]


def open_shot(plan, folder, which):
    """Save one shot as a .blend and open it in its own Blender window."""
    says = [re.sub(r"[^a-z' ]", "", s["say"].lower()) for s in plan["shots"]]
    if which.isdigit():
        hits = [int(which)] if int(which) < len(says) else []
    else:
        hits = [i for i, t in enumerate(says) if re.sub(r"[^a-z' ]", "", which.lower()) in t]
    if len(hits) != 1:
        die("'{}' matches {} shots. Shots:\n{}".format(which, len(hits), "\n".join(
            "  {:>2}  {}".format(i, s["say"]) for i, s in enumerate(plan["shots"]))))
    i, s = hits[0], plan["shots"][hits[0]]
    path = os.path.join(os.path.abspath(folder), "shot{:02d}.blend".format(i))
    job = path[:-6] + ".json"
    json.dump({"size": [1080, 1920], "samples": 16, "shots": [dict(scene(s), id=i, save=path)]}, open(job, "w"))
    r = subprocess.run(blender(job), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    os.remove(job)
    if r.returncode or "SAVED" not in r.stdout:
        die("could not save the shot\n" + r.stdout[-1500:])
    print("shot {}: \"{}\" saved as {}".format(i, s["say"], path))
    if sys.platform == "darwin" and ".app/" in BLENDER:  # -n: a new window, so other open Blender work is untouched
        subprocess.run(["open", "-n", "-a", BLENDER.split(".app/")[0] + ".app", "--args", path], check=True)
    else:
        subprocess.Popen([BLENDER, path], start_new_session=True)
    print("opening in Blender: press Space to play")


def sheet(plan, folder):
    files = [os.path.join(s["dir"], "{:04d}.jpg".format(p)) for s in plan["shots"] for p in s["picks"]]
    cols = 9 if len(files) <= 36 else 12
    args = [x for f in files for x in ("-i", f)]
    w = 200
    chain = "".join("[{}]scale={}:-2,setsar=1[a{}];".format(i, w, i) for i in range(len(files)))
    pos = "|".join("{}_{}".format((i % cols) * w, (i // cols) * int(w * 16 / 9 + 1) // 2 * 2) for i in range(len(files)))
    out = os.path.join(folder, "draft.jpg")
    subprocess.run([FF, "-y", "-v", "error", *args, "-filter_complex", chain + "".join("[a{}]".format(i) for i in range(len(files)))
                    + "xstack=inputs={}:layout={}:fill=black".format(len(files), pos), "-frames:v", "1", "-q:v", "3", out], check=True)
    print("a still for every camera stop, in order, {} per row: {}".format(cols, out))


def rows(plan, folder):
    """motion0.jpg, motion1.jpg ...: ten shots each, one row per shot."""
    from PIL import Image, ImageDraw
    for k in range(0, len(plan["shots"]), 10):
        part = plan["shots"][k:k + 10]
        out = Image.new("RGB", (8 * 200, 356 * len(part)))
        for r, s in enumerate(part):
            for c, p in enumerate(s["picks"]):
                out.paste(Image.open(os.path.join(s["dir"], "{:04d}.jpg".format(p))).resize((200, 356)), (c * 200, r * 356))
            ImageDraw.Draw(out).text((6, r * 356 + 4), str(k + r), fill="white", stroke_width=3, stroke_fill="black", font_size=30)
        out.save(os.path.join(folder, "motion{}.jpg".format(k // 10)), quality=86)
    print("eight frames of every shot, one row per shot:", os.path.join(folder, "motion*.jpg"))


def captions(words, total, folder):
    def stamp(t):
        return "{}:{:02d}:{:05.2f}".format(int(t // 3600), int(t // 60 % 60), t % 60)
    head = ("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,"
            "BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            "Style: w,Arial Rounded MT Bold,124,&H00FFFFFF,&H00100C0A,&H80000000,0,1,9,3,5,40,40,0,1\n"
            "[Events]\nFormat: Layer,Start,End,Style,Text\n")
    rows = []
    for i, (w, a, b, key) in enumerate(words):
        end = words[i + 1][1] if i + 1 < len(words) else total / FPS
        end = min(end, b + .45)
        clean = w.strip(".,;:!\"“”") or w
        clean = clean if clean in ("I",) or clean.startswith("I'") else clean.lower()
        color = "\\c&H3CD8FF&" if key else ""
        rows.append("Dialogue: 0,{},{},w,{{\\pos(540,1265)\\fscx82\\fscy82\\t(0,70,\\fscx100\\fscy100){}}}{}".format(stamp(a), stamp(end), color, clean))
    path = os.path.join(folder, "captions.ass")
    open(path, "w").write(head + "\n".join(rows) + "\n")
    return path


def load(path):
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def mix(plan, total, folder):
    n = int(total / FPS * RATE)
    out = np.zeros((n, 2), np.float32)

    def lay(a, at, gain):
        i = int(at * RATE)
        a = a[:max(0, n - i)]
        out[i:i + len(a)] += a * 10 ** (gain / 20)

    for s in plan["shots"]:
        for name, u, gain, *stay in s.get("sfx", []):
            a = load(sound(name))
            a /= np.abs(a).max() + 1e-9
            loud = np.abs(a).max(1) > .02
            a = a[loud.argmax():]  # skip silence so the hit lands on time
            if stay:  # "stay": ends with its shot (fire, rain, a crowd)
                a = a[:int(max(.1, (1 - u) * s["frames"] / FPS) * RATE)].copy()
                k = min(len(a), RATE // 8)
                a[-k:] *= np.linspace(1, 0, k)[:, None]
            lay(a, (s["start"] + u * s["frames"]) / FPS, gain - 12)
    for name, first, last in plan.get("music", []):
        a = load(sound("music_" + name))
        a *= 10 ** (-31 / 20) / (np.sqrt((a ** 2).mean()) + 1e-9)
        t0 = plan["shots"][first]["start"] / FPS
        t1 = (plan["shots"][last]["start"] + plan["shots"][last]["frames"]) / FPS
        want = int((t1 - t0) * RATE)
        fade = int(.4 * RATE)
        while len(a) < want:  # loop with a crossfade
            r = np.linspace(0, 1, fade)[:, None]
            a = np.concatenate([a[:-fade], a[-fade:] * (1 - r) + a[:fade] * r, a[fade:]])
        a = a[:want].copy()
        a[:fade // 4] *= np.linspace(0, 1, fade // 4)[:, None]
        a[-fade:] *= np.linspace(1, 0, fade)[:, None]
        lay(a, t0, plan.get("music_gain", 0))
    # effects and music dip while the narrator speaks: fast down, slow back up
    talk = load(os.path.join(folder, "voice.wav"))[:n]
    hop = RATE // 100
    level = np.abs(np.pad(talk[:, 0], (0, n - len(talk) + hop))[:(n // hop + 1) * hop]).reshape(-1, hop).max(1)
    duck, g = np.zeros(len(level)), 0.0
    for i in range(len(level)):
        want = 1.0 if level[i:i + 4].max() > .03 else 0.0  # looks 40 ms ahead
        g += (want - g) * (.5 if want > g else .06)
        duck[i] = g
    gain = 10 ** (-plan.get("duck", 8) * np.interp(np.arange(n), np.arange(len(duck)) * hop, duck) / 20)
    out *= gain[:, None].astype(np.float32)
    out[:len(talk)] += talk
    path = os.path.join(folder, "mix.wav")
    subprocess.run([FF, "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-af",
                    "alimiter=limit=0.8:level=0,loudnorm=I=-16:TP=-1.5:LRA=9", "-ar", str(RATE), path], input=out.tobytes(), check=True)
    return path


def assemble(plan, words, total, folder, mark="", name=None, size=(1080, 1920), step=1):
    seq = os.path.join(folder, "sequence")
    shutil.rmtree(seq, ignore_errors=True)
    os.makedirs(seq)
    k = 0
    for s in plan["shots"]:
        for i in range(s["frames"]):
            os.symlink(os.path.join(s["dir"], "{:04d}.jpg".format(i // step * step)), os.path.join(seq, "{:05d}.jpg".format(k)))
            k += 1
    subs, audio = captions(words, total, folder), mix(plan, total, folder)
    w, h = size
    chain = ("[0:v]scale={}:{}:flags=lanczos,format=gbrp,split[a][b];[b]lutrgb=r='clip((val-175)*3,0,255)':g='clip((val-175)*3,0,255)':b='clip((val-175)*3,0,255)',"
             "scale=iw/4:-2,gblur=sigma=9,scale={}:{}[g];[a][g]blend=all_mode=screen:all_opacity=0.28,"
             "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,eq=contrast=1.05:saturation=1.12,vignette=PI/11[v0]").format(w, h, w, h)
    last, n = "v0", 0
    for s in plan["shots"]:
        d = s["frames"] / FPS
        if s.get("flash"):
            n += 1
            f = "fade=t=in:st={:.3f}:d={:.3f}:alpha=1".format(d * .55, d * .4) if s["flash"] == "out" else "fade=t=out:st=0.05:d=0.6:alpha=1"
            chain += ";color=white:s={}x{}:r={}:d={:.3f},format=yuva420p,{},setpts=PTS+{:.4f}/TB[f{}];[{}][f{}]overlay=eof_action=pass[v{}]".format(
                w, h, FPS, d, f, s["start"] / FPS, n, last, n, n)
            last = "v{}".format(n)
    chain += ";[{}]ass={},format=yuv420p[v]".format(last, os.path.basename(subs))
    out = os.path.abspath(os.path.join(folder, (name or os.path.basename(os.path.abspath(folder))) + mark + ".mp4"))
    subprocess.run([FF, "-y", "-v", "error", "-framerate", str(FPS), "-i", "sequence/%05d.jpg", "-i", os.path.basename(audio),
                    "-filter_complex", chain, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", "{:.3f}".format(total / FPS), out], check=True, cwd=folder)
    shutil.rmtree(seq, ignore_errors=True)  # a synced Desktop can add copies while this runs; the video is already saved
    print("finished: {} ({:.1f} MB)".format(out, os.path.getsize(out) / 1e6))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--check", action="store_true")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--motion", action="store_true", help="eight small frames of every shot, to check movement before the full render")
    p.add_argument("--preview", action="store_true", help="preview.mp4: small and rough (7 pictures a second), with the real voice, sound and captions, to show before the final render")
    p.add_argument("--hands", action="store_true", help="only check that everything held is gripped, not clipped, and visible")
    p.add_argument("--redo", help="after a library change, re-render only these shots, e.g. 0,12")
    p.add_argument("--open", metavar="SHOT", help="save one shot as a .blend and open it in Blender")
    p.add_argument("--test", action="store_true", help="full render of a story that is not cleared as original; not for publishing")
    a = p.parse_args()
    folder = os.path.abspath(a.folder)
    plan = json.load(open(os.path.join(folder, "plan.json")))
    dress(plan)
    furnish(plan)
    validate(plan)
    problem = originality(plan)
    if problem and not (a.check or a.draft or a.motion or a.preview or a.open or a.test):
        die(problem + "; see references/originality.md (--test renders a private test anyway)")
    if problem:
        print("NOT READY TO PUBLISH: " + problem)
    info, words, total = timeline(plan, folder)
    report(plan, words, total, info)
    if a.check:
        return
    if a.open:
        open_shot(plan, folder, a.open)
        return
    bad = hands(plan, folder)
    if a.hands:
        return
    if bad and not (a.draft or a.motion or a.preview):
        die("fix the BAD lines above first; where it is meant, set \"held_ok\": true or \"watch_ok\": [\"camera\"] (the word after the shot number) on that shot")
    if a.preview:
        render(plan, folder, [360, 640], 10, "preview", None if a.redo is None else [int(x) for x in a.redo.split(",") if x])
        assemble(plan, words, total, folder, name="preview", size=(540, 960), step=4)
        return
    if a.motion:
        render(plan, folder, [216, 384], 4, 8)
        rows(plan, folder)
        return
    size, samples = ([360, 640], 12) if a.draft else ([810, 1440], 16)  # scaled up in assemble()
    render(plan, folder, size, samples, a.draft, None if a.redo is None else [int(x) for x in a.redo.split(",") if x])
    if a.draft:
        sheet(plan, folder)
    else:
        assemble(plan, words, total, folder, "_TEST" if problem else "")


if __name__ == "__main__":
    main()
