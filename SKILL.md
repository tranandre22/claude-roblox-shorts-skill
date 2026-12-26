---
name: roblox-shorts
description: Make a finished 9:16 blocky-character story Short (script, narration, animation, sound, captions) from a one-line idea such as "a town where nobody can lie". Use when the user asks for a Roblox-style Short, an "in this town" or "in this world" story video, a new character, set or sound for them, or changes to one already made.
---

# Roblox-style Shorts

You write one small plan file. Fixed scripts do the voice, animation, sound, captions and export. Do not write Blender code for a video, and do not read the scripts unless something breaks.

All commands run from this folder with `.venv/bin/python`. New computer: run `setup/check_setup.py` first.

A new computer also needs the character rig: download it free from https://mrxen0.gumroad.com/l/xrdqsb and run `setup/import_rig.py` (command at the top of that file). Never commit the rig.

## Steps
1. **Story.** Read [references/storytelling.md](references/storytelling.md). Unless the user gave a full story, offer 3 one-line ideas (rule + twist) and let them pick.
2. **Originality.** Before writing the script, search for the idea with [references/originality.md](references/originality.md). Check every idea you pitch, and drop the taken ones first. Record it in the plan; without a clear verdict there is no final video. Then write the script twist-first, with all five parts: hook, exposition, rising, climax, resolution. Run the "Clear and captivating" checks and the cold read in storytelling.md, then get the user's yes on the script before recording.
3. **Plan.** Create `projects/<name>/plan.json`. Copy the shape of [examples/bell_town.json](examples/bell_town.json) (format only: its rule is widely used already); options are in [references/plan-format.md](references/plan-format.md); faces, outfits, skins and acts in [references/characters.md](references/characters.md).
4. **Voice and timing.** `scripts/make.py projects/<name> --check` records the narration and reports pace, cuts and story shares. Fix the script here, before any rendering. Each new wording costs about 0.4 ElevenLabs credits per character.
5. **Draft.** `scripts/make.py projects/<name> --draft` makes `draft.jpg`, one still for every place the camera stops. Look at it once, list every problem, fix them all in one edit, redraw. Check: the face is visible and in the upper two thirds; nobody blocks the subject; nothing important sits behind the captions (60-72% down); the clue shots are readable; neighbouring shots differ in size, angle or light. Then `--motion` (two minutes for 60 shots): eight small frames of every shot in `motion*.jpg`, one row per shot. Look for things that float, start inside a flame or smoke, or whip through a wall or a head. Then `--preview` makes `preview.mp4`, a rough video with the real voice, sound and captions: show it to the user with stills, and start the full render only after their yes.
   **Held items must be gripped, whole and visible.** Every draft, motion and final run measures each one and prints a `HELD` line (`--hands` runs only this check, about 25 s): clipped by an arm, floating away from the hands, hidden, cut off at the edge, or under the captions. The final render stops on any `HELD BAD`. Fix the shot (usually `angle`, `height` or a lower `z`, or whoever stands in the way); set `"held_ok": true` on a shot only when hiding it is the point, such as a throw seen from behind.
   **Arms, mouths, speakers, camera, driving.** The same run prints `WATCH BAD` for each of these, on every shot, and the final render stops on them (`"watch_ok": ["camera"]` on a shot only where it is meant):
   - ARMS: a straight elbow with the arm laid across the body.
   - MOUTH: a mouth that moves without that person speaking.
   - SPEAKER: the one who speaks is out of the picture, covered, turned away, or smaller than somebody else.
   - CAMERA: a move that shows somebody on the way who belongs to neither the framing before nor the one after.
   - CRASH: a vehicle driving through a building, tree or lamp.
   - STRING: a beard string cutting through the hat or head.
6. **Final.** Run `scripts/make.py projects/<name>` in the background. Watch the result by pulling a few frames, then give the user the mp4 path.

Changing one shot re-renders only that shot, unless its new wording shifts the narration. Changing a character, outfit or skin re-renders only the shots it appears in; changing the Blender scripts re-renders everything, unless you name the shots it matters for: `--redo 8,9` (`--redo ""` for a change of sound only).

To let the user look around a scene: `scripts/make.py projects/<name> --open <shot number from 0, or words from it>` saves it as a `.blend` and opens it in its own Blender window. It is a copy for looking: edits there never reach the video, so turn what they want changed into a plan, `cast.json` or `stage.py` change.

## Rules
- Original characters, names, plots and lines only. Never imitate a specific channel's character, a real person, or a Roblox logo.
- Audience is everyone, not young children. The narrator is set in `scripts/voice.py`; do not change it unasked.
- Pacing targets (measured, see [references/style-study.md](references/style-study.md)): the picture changes within 2.5 s; 14-25 hard cuts a minute plus about 30 camera moves; nothing holds longer than 4 s; a sentence starts on a cut or a move.
- Camera: one travelling camera, few cuts. Stay in a shot while place and time stay the same: whip to whoever the words turn to, glide around someone while a feeling builds (`cam.then` in the plan format). Cut only for a new place, time or light, or when someone must jump position. Do not repeat the same size and angle twice in a row.
- **Stay with the one who speaks or is the focal point.** From the first to the last word of a quote the camera never goes to somebody else, not even for a second and back: push in, circle, change the height instead. Reactions come after the line or before it. While the narrator talks about one person, do not cut away to a bystander either. `make.py` refuses a plan that leaves a speaker mid-quote.
- **Mouths move only on spoken dialogue.** The narrator is never lip-synced, not even when the hero is the narrator. Put the words in quotes in `say` and `"talk": true` on the one who says them; the mouth then follows exactly those words. A quote with no speaker, or `talk` with no quote, is refused; a letter or a voice from off screen takes `"offscreen": true` on the shot.
- **Arms bend at the elbow.** Folded arms: act `crossed`. In a new act, a hand in front of the body needs `bend` (where the elbow goes), see the notes in `scripts/people.py`.
- **Anything that drives stays on a road.** `winter` has one leaving town, `hideout` one past the barn, `cliff` one to the edge (`plan-format.md`); in another place build one with `sets.road` first.
- A quiet `whoosh` (-12 to -14 dB) on the bigger whips; not on every one.
- Light tells the story: day = normal, night = danger, snow = memory, dawn = release. Change light or place at each new part.
- Give someone something to do in every shot: an act, a face change, `then_act`, `look_at`. Do not leave the main character on `idle`; pick the act that shows the feeling of the line.
- Characters wear items we make. Real Marketplace items only as [references/roblox-items.md](references/roblox-items.md) allows.
- Whatever someone holds, use `in_hands`: it puts the hands on the item in every act, walking included. Never place a held thing by hand. A new kind of item needs a line in `people.GRIP` (where the hands go) and a place in `sets.in_hands` that touches them; then run `--hands`.
- Never print or commit `.env`. Finished videos, audio and frames stay out of git.

## Growing the library (reuse first)
- Sound: `scripts/sfx.py <name> <seconds> "<description>"`. See `library/sounds/index.json` for what exists. Music is named `music_<name>`; new music and clean loops: `scripts/music.py` (about 750-900 credits a minute, ask first).
- Character, face, outfit or skin: data only, no code; see `references/characters.md`. To paint a new look, use the `roblox-skin` skill (`.claude/skills/roblox-skin/SKILL.md`). For a new hair from pictures, use `roblox-hair` (`.claude/skills/roblox-hair/SKILL.md`).
- Place, light, act or effect: add a small function or table row in `scripts/stage.py` (acts: `scripts/people.py`, clothing pieces: `scripts/wardrobe.py`), then document it in `references/plan-format.md`.
- After each video, add its rule and twist to `library/stories.json`, and note what the user liked or disliked in `references/lessons.md`, and follow it next time.
