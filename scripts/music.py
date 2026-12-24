#!/usr/bin/env python3
"""Make original background music with ElevenLabs Music (about 900 credits a minute; ask the user before spending).

  .venv/bin/python scripts/music.py dreamy 20 "100 BPM, 4/4, A minor, 8 bars, soft music box ..." out/

  .venv/bin/python scripts/music.py --loop out/dreamy.mp3 7.19 19.2 out/dreamy_loop.mp3

The first form saves out/<name>.mp3 as it came. --loop cuts a piece that repeats in time: give a beat to start on and
a length in whole bars (bar = beats * 60 / BPM). It keeps .4 s extra, which make.py's crossfade uses up. Never name an artist, song, album or label in the description (ElevenLabs' terms).
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

import imageio_ffmpeg
import numpy as np

from voice import api_key


def call(path, body=None):
    request = urllib.request.Request("https://api.elevenlabs.io/v1/" + path, body and json.dumps(body).encode(),
                                     {"xi-api-key": api_key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as r:
            return r.headers, r.read()
    except urllib.error.HTTPError as e:
        sys.exit("ElevenLabs error {}: {}".format(e.code, e.read().decode(errors="replace")[:400]))


def make(name, seconds, prompt, folder):
    path = os.path.join(folder, name + ".mp3")
    if os.path.exists(path):
        return "{}: already made".format(path)
    headers, data = call("music?output_format=mp3_44100_128", {
        "prompt": prompt, "music_length_ms": int(seconds * 1000), "model_id": "music_v2_5", "force_instrumental": True})
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return "{}: made, {} credits".format(path, headers.get("character-cost"))


def loop(source, start, length, out, tone=""):
    """Starts .35 s before the beat, so the crossfade is over when the first note lands. When the piece is too short to
    leave .4 s over, its own beginning is joined on with a 30 ms crossfade. `tone` is an optional ffmpeg filter."""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    raw = subprocess.run([ff, "-v", "error", "-i", source, *(["-af", tone] if tone else []), "-ac", "2", "-ar", "44100",
                          "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2)
    first, n, extra, join = (int(max(0, v) * 44100) for v in (start - .35, length, .4, .03))
    piece = a[first:first + n + extra]
    if len(piece) < n + extra:
        if len(piece) < n + join:
            sys.exit("{} is too short for a {} s loop".format(source, length))
        r = np.linspace(0, 1, join)[:, None]
        piece = np.concatenate([piece[:n], piece[n:n + join] * (1 - r) + piece[:join] * r, piece[join:extra]])
    subprocess.run([ff, "-y", "-v", "error", "-f", "f32le", "-ar", "44100", "-ac", "2", "-i", "-", "-b:a", "192k", out],
                   input=piece.astype(np.float32).tobytes(), check=True)


if __name__ == "__main__":
    if len(sys.argv) in (6, 7) and sys.argv[1] == "--loop":
        loop(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), *sys.argv[5:])
        sys.exit()
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    print(make(sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]))
