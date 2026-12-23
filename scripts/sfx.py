#!/usr/bin/env python3
"""Add a reusable sound effect to library/sounds with ElevenLabs. Existing names are never re-made.

  .venv/bin/python scripts/sfx.py bell_toll 3 "single deep church bell toll, close, long ring"
  .venv/bin/python scripts/sfx.py --missing      re-make every indexed sound that is not on this computer
"""
import json
import os
import sys
import urllib.error
import urllib.request

from voice import ROOT, api_key

SOUNDS = os.path.join(ROOT, "library", "sounds")
INDEX = os.path.join(SOUNDS, "index.json")


def make(name, seconds, prompt):
    path = os.path.join(SOUNDS, name + ".mp3")
    if os.path.exists(path):
        return "{}: already in library".format(name)
    body = {"text": prompt, "duration_seconds": seconds, "prompt_influence": 0.5}
    request = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation", json.dumps(body).encode(),
                                     {"xi-api-key": api_key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as r:
            cost, data = r.headers.get("character-cost"), r.read()
    except urllib.error.HTTPError as e:
        sys.exit("ElevenLabs error {}: {}".format(e.code, e.read().decode(errors="replace")[:300]))
    os.makedirs(SOUNDS, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    index = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
    index[name] = {"seconds": seconds, "prompt": prompt, "source": "ElevenLabs sound effects, paid plan"}
    with open(INDEX, "w") as f:
        json.dump(index, f, indent=1, sort_keys=True)
    return "{}: made, {} credits".format(name, cost)


if __name__ == "__main__":
    if sys.argv[1:] == ["--missing"]:
        for key, v in json.load(open(INDEX)).items():
            print(make(key, v["seconds"], v["prompt"]))
        sys.exit()
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    print(make(sys.argv[1], float(sys.argv[2]), sys.argv[3]))
