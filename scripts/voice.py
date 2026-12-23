#!/usr/bin/env python3
"""Turn narration text into a finished voice track plus word timings.

  .venv/bin/python scripts/voice.py --text "In this world..." --out projects/demo/voice
  .venv/bin/python scripts/voice.py --file line.txt --out projects/demo/line01

Writes <out>.wav (48 kHz, about -17 LUFS) and <out>.words.json ([word, start, end] in seconds).
--speed plays the voice faster AND higher, like speeding up a tape (1.3 = +4.5 semitones).
--max-pause shortens silences; --wpm then adjusts pace, without changing pitch, to hit a target.
Every ElevenLabs take is cached in .cache/voice, so identical text never costs credits twice.
"""
import argparse
import base64
import hashlib
import json
import math
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache", "voice")
VOICES = {"adam": "pNInz6obpgDQGcFmaJgB"}
RATE = 44100  # sample rate of the audio requested from ElevenLabs


def api_key():
    key = os.environ.get("ELEVENLABS_API_KEY")
    path = os.path.join(ROOT, ".env")
    if not key and os.path.exists(path):
        with open(path) as f:
            for line in f:
                name, _, value = line.strip().partition("=")
                if name.replace("export ", "").strip() == "ELEVENLABS_API_KEY":
                    key = value.strip().strip("'\"")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is missing from .env")
    return key


def fetch(text, voice, model, settings):
    """Return (mp3 path, alignment, credits spent), using the cache when possible."""
    voice_id = VOICES.get(voice.lower(), voice)
    body = {"text": text, "model_id": model, "voice_settings": settings}
    digest = hashlib.sha256(json.dumps([voice_id, body], sort_keys=True).encode()).hexdigest()[:20]
    mp3, meta = (os.path.join(CACHE, digest + ext) for ext in (".mp3", ".json"))
    if os.path.exists(mp3) and os.path.exists(meta):
        with open(meta) as f:
            return mp3, json.load(f), 0
    url = "https://api.elevenlabs.io/v1/text-to-speech/{}/with-timestamps?output_format=mp3_44100_128".format(voice_id)
    request = urllib.request.Request(url, json.dumps(body).encode(), {
        "xi-api-key": api_key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            cost = response.headers.get("character-cost")
            data = json.load(response)
    except urllib.error.HTTPError as e:
        sys.exit("ElevenLabs error {}: {}".format(e.code, e.read().decode(errors="replace")[:400]))
    alignment = data.get("alignment")
    if not alignment:
        sys.exit("ElevenLabs returned no word timings for model " + model)
    os.makedirs(CACHE, exist_ok=True)
    with open(mp3, "wb") as f:
        f.write(base64.b64decode(data["audio_base64"]))
    with open(meta, "w") as f:
        json.dump(alignment, f)
    return mp3, alignment, int(cost) if cost and cost.isdigit() else len(text)


def tighten(samples, max_pause):
    """Shorten silences to max_pause seconds. Returns (samples, function mapping old time to new)."""
    import numpy as np
    hop = RATE // 100
    level = np.sqrt((samples[:len(samples) // hop * hop].reshape(-1, hop) ** 2).mean(axis=1))
    quiet = np.append(level < 10 ** (-42 / 20), False)
    keep, cuts, start = int(max_pause * RATE), [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = i
        elif not q and start is not None:
            a, b = start * hop, i * hop
            allowed = 0 if start == 0 else keep
            if b - a > allowed:
                cuts.append((a + allowed // 2, b - (allowed - allowed // 2)))
            start = None
    if start is not None:  # trailing silence
        cuts.append((min(start * hop + keep, len(samples)), len(samples)))
    mask = np.ones(len(samples), bool)
    for a, b in cuts:
        mask[a:b] = False

    def remap(t):
        return t - sum(max(0, min(t, b / RATE) - a / RATE) for a, b in cuts)
    return samples[mask], remap


def words(alignment, retime):
    out, current = [], None
    for char, start, end in zip(alignment["characters"], alignment["character_start_times_seconds"],
                                alignment["character_end_times_seconds"]):
        if char.isspace():
            current = None
        elif current is None:
            current = [char, retime(start), retime(end)]
            out.append(current)
        else:
            current[0] += char
            current[2] = retime(end)
    return [[w, round(a, 3), round(b, 3)] for w, a, b in out]


def make(text, out, voice="adam", model="eleven_v3", speed=1.3, max_pause=0.12, wpm=265,
         stability=0.5, similarity=0.75, style=0.0):
    import imageio_ffmpeg
    import numpy as np
    mp3, alignment, spent = fetch(text, voice, model, {
        "stability": stability, "similarity_boost": similarity, "style": style})
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    pcm = subprocess.run([ffmpeg, "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, stdout=subprocess.PIPE).stdout
    samples, remap = tighten(np.frombuffer(pcm, np.float32), max_pause * speed)
    count = len(text.split())
    tempo = max(1.0, min(2.0, wpm / (count / (len(samples) / RATE / speed) * 60))) if wpm else 1.0
    chain = "asetrate={},aresample=48000,atempo={:.4f},loudnorm=I=-17:TP=-1.5:LRA=7".format(round(RATE * speed), tempo)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-af", chain, "-ar", "48000", "-ac", "1", out + ".wav"], check=True, input=samples.tobytes())
    timed = words(alignment, lambda t: remap(t) / (speed * tempo))
    with open(out + ".words.json", "w") as f:
        json.dump(timed, f)
    seconds = timed[-1][2] - timed[0][1]
    return {"out": out + ".wav", "seconds": round(timed[-1][2], 2), "wpm": round(len(timed) / seconds * 60),
            "semitones": round(12 * math.log2(speed), 1), "tempo": round(tempo, 2), "credits": spent}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--text")
    source.add_argument("--file")
    p.add_argument("--out", required=True, help="output path without extension")
    p.add_argument("--voice", default="adam", help="name in VOICES or an ElevenLabs voice id")
    p.add_argument("--model", default="eleven_v3")
    for name, default in (("speed", 1.3), ("max-pause", 0.12), ("wpm", 265), ("stability", 0.5), ("similarity", 0.75), ("style", 0.0)):
        p.add_argument("--" + name, type=float, default=default)
    a = vars(p.parse_args())
    path = a.pop("file")
    if path:
        with open(path) as f:
            a["text"] = f.read()
    a["text"] = " ".join(a["text"].split())
    if not a["text"]:
        sys.exit("No text to speak")
    print(json.dumps(make(**a)))


if __name__ == "__main__":
    main()
