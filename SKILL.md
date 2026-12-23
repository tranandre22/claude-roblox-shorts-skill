---
name: roblox-shorts
description: Make a finished 9:16 blocky-character story Short (script, narration, animation, sound, captions) from a one-line idea such as "a town where nobody can lie". Use when the user asks for a Roblox-style Short, an "in this town" or "in this world" story video, a new character, set or sound for them, or changes to one already made.
---

# Roblox-style Shorts

You write one small plan file. Fixed scripts do the voice, animation, sound, captions and export. Do not write Blender code for a video, and do not read the scripts unless something breaks.

All commands run from this folder with `.venv/bin/python`. New computer: run `setup/check_setup.py` first.

## Steps
1. **Story.** Read [references/storytelling.md](references/storytelling.md). Unless the user gave a full story, offer 3 one-line ideas (rule + twist) and let them pick. Then write the script twist-first, with all five parts: hook, exposition, rising, climax, resolution.
2. **Plan.** Create `projects/<name>/plan.json`. Copy the shape of [examples/bell_town.json](examples/bell_town.json); options are in [references/plan-format.md](references/plan-format.md).
3. **Voice and timing.** `scripts/make.py projects/<name> --check` records the narration and reports pace, cuts and story shares. Fix the script here, before any rendering. Each new wording costs about 0.4 ElevenLabs credits per character.
4. **Draft.** `scripts/make.py projects/<name> --draft` makes `draft.jpg`, two stills per shot. Look at it once, list every problem, fix them all in one edit, redraw. Check: the face is visible and in the upper two thirds; nobody blocks the subject; nothing important sits behind the captions (60-72% down); the clue shots are readable; neighbouring shots differ in size, angle or light.
5. **Final.** Run `scripts/make.py projects/<name>` in the background. Watch the result by pulling a few frames, then give the user the mp4 path.

Changing one shot re-renders only that shot, unless its new wording shifts the narration. Changing `stage.py` or `cast.json` re-renders everything.

To let the user look around a scene: `scripts/make.py projects/<name> --open <shot number from 0, or words from it>` saves it as a `.blend` and opens it in its own Blender window. It is a copy for looking: edits there never reach the video, so turn what they want changed into a plan, `cast.json` or `stage.py` change.

## Rules
- Original characters, names, plots and lines only. Never imitate a specific channel's character, a real person, or a Roblox logo.
- Audience is everyone, not young children. The narrator is set in `scripts/voice.py`; do not change it unasked.
- Pacing targets (measured, see [references/style-study.md](references/style-study.md)): first cut under 2.5 s, 30-55 cuts a minute, median shot 1.0-1.7 s, a new sentence starts on a cut.
- Camera: push in by default (speed 6-12), faster on reveals (16-25). Do not repeat the same size and angle twice in a row.
- Light tells the story: day = normal, night = danger, snow = memory, dawn = release. Change light or place at each new part.
- Give someone something to do in every shot: a face change, a step, a vanish, a swing.
- Never print or commit `.env`. Finished videos, audio and frames stay out of git.

## Growing the library (reuse first)
- Sound: `scripts/sfx.py <name> <seconds> "<description>"`. See `library/sounds/index.json` for what exists. Music is named `music_<name>`.
- Character: add a line to `library/characters/cast.json`; no code needed.
- Place, light, act, face or effect: add a small function or table row in `scripts/stage.py`, then document it in `references/plan-format.md`.
- After each video, note what the user liked or disliked in `references/lessons.md`, and follow it next time.
