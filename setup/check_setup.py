#!/usr/bin/env python3
"""Check that this Mac has everything the roblox-shorts skill needs.

Run:  .venv/bin/python setup/check_setup.py [--json]
Exit code is 0 when every required item is OK, otherwise 1.
Standard library only, so it still runs when the environment is broken.
"""
import glob
import json
import os
import platform
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")
LIBRARY = os.path.join(ROOT, "library")
MIN_BLENDER = (5, 1)

OK, MISSING, TODO = "OK", "MISSING", "TODO"  # TODO = needed later, not a failure


def run(cmd, timeout=30):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=timeout)
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def venv(code):
    return run([VENV_PY, "-c", code])


def computer():
    mem = run(["sysctl", "-n", "hw.memsize"])[1]
    gb = int(mem) // 2 ** 30 if mem.isdigit() else 0
    chip = run(["sysctl", "-n", "machdep.cpu.brand_string"])[1]
    good = platform.system() == "Darwin" and "Apple" in chip and gb >= 8
    return "{}, {} GB, macOS {}".format(chip, gb, platform.mac_ver()[0]), \
        OK if good else MISSING, "needs an Apple Silicon Mac with 8 GB or more"


def python():
    code, out = venv("import platform;print(platform.python_version(), platform.machine())")
    good = code == 0 and out.startswith("3.12.") and out.endswith("arm64")
    return out if code == 0 else "no .venv", OK if good else MISSING, \
        "create .venv with Python 3.12 (arm64)"


def ffmpeg():
    code, exe = venv("import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())")
    if code:
        return "not found", MISSING, "install imageio-ffmpeg in .venv"
    code, out = run([exe, "-version"])
    m = re.search(r"ffmpeg version (\S+)", out)
    return m.group(1) if m else "broken", OK if code == 0 and m else MISSING, \
        "reinstall imageio-ffmpeg in .venv"


def blender():
    found = []
    for app in glob.glob("/Applications/Blender*.app"):
        out = run([os.path.join(app, "Contents/MacOS/Blender"), "--version"])[1]
        m = re.search(r"Blender (\d+)\.(\d+)\.(\d+)", out)
        if m:
            found.append((tuple(map(int, m.groups())), app))
    if not found:
        return "not found", MISSING, "install from blender.org/download"
    version, app = max(found)
    return "{} ({})".format(".".join(map(str, version)), os.path.basename(app)), \
        OK if version[:2] >= MIN_BLENDER else MISSING, \
        "needs {}.{}+ from blender.org/download".format(*MIN_BLENDER)


def voices():
    hub = os.environ.get("HF_HUB_CACHE") or os.path.join(
        os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface"), "hub")
    snap = os.path.join(hub, "models--hexgrad--Kokoro-82M", "snapshots", "*")
    model = glob.glob(os.path.join(snap, "kokoro-v1_0.pth"))
    count = len(glob.glob(os.path.join(snap, "voices", "*.pt")))
    code, _ = venv("import importlib.util as u,sys;"
                   "sys.exit(not all(map(u.find_spec,('kokoro','soundfile','en_core_web_sm'))))")
    good = code == 0 and model and count
    return "Kokoro, {} voices".format(count) if good else "incomplete", \
        OK if good else MISSING, "install kokoro and download its model"


def git():
    local = os.path.expanduser("~/.local/bin/git")  # standalone build, if installed
    code, out = run([local if os.path.exists(local) else "git", "--version"])
    return out.replace("git version ", "") if code == 0 else "broken", \
        OK if code == 0 else MISSING, "install Apple Command Line Tools; if already installed, move the old folder aside first"


def assets(folder, extensions):
    def check():
        n = sum(name.lower().endswith(extensions)
                for _, _, names in os.walk(os.path.join(LIBRARY, folder)) for name in names)
        return "{} files".format(n), OK if n else TODO, "add to library/{}/".format(folder)
    return check


CHECKS = [
    ("computer", computer),
    ("python", python),
    ("ffmpeg", ffmpeg),
    ("blender", blender),
    ("voices", voices),
    ("git", git),
    ("characters", assets("characters", (".blend",))),
    ("animations", assets("animations", (".blend",))),
    ("sets", assets("sets", (".blend",))),
    ("props", assets("props", (".blend",))),
    ("sound effects", assets("sounds", (".wav", ".mp3", ".ogg", ".flac"))),
]


def main():
    with ThreadPoolExecutor(len(CHECKS)) as pool:
        results = list(pool.map(lambda c: c[1](), CHECKS))
    rows = [{"item": name, "found": found, "status": status, "fix": "" if status == OK else fix}
            for (name, _), (found, status, fix) in zip(CHECKS, results)]
    if "--json" in sys.argv[1:]:
        print(json.dumps(rows))
    else:
        for r in rows:
            print("{item:<14} {found:<36} {status:<8} {fix}".format(**r).rstrip())
    return int(any(r["status"] == MISSING for r in rows))


if __name__ == "__main__":
    sys.exit(main())
