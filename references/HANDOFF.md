# Handoff (updated 2026-12-25)
Goal: a `/roblox-shorts` skill that turns one idea into a finished 9:16 story Short, with low token use.

Done
- Mac set up: Python 3.12 `.venv`, ffmpeg 9 (via imageio-ffmpeg), Blender 5.3.1, git at `~/.local/bin/git`. Check: `.venv/bin/python setup/check_setup.py`.
- Repo connected (public, private noreply email). The skill is pushed to main.
- 5 reference Shorts measured: `style-study.md`, `measurements.json`. Do not re-watch them.

Decisions
- Claude writes one small plan file per video; fixed scripts do voice, build, render, assembly. Blender runs in the background, not through the live connector.
- Original blocky characters only. No Roblox logo, no copied designs, names or lines (v1's heroine closely resembles an existing anime character).
- Large assets, audio and videos stay out of git.
- Audience: everyone (general audience, normally "not made for kids"). Themes, humor and wording must genuinely suit older viewers too; no child-directed framing or marketing. Comment-question endings are allowed.

Built 2026-12-23
- The skill: `SKILL.md`, story rules, plan format, `scripts/` (voice, sfx, stage, make), 7 characters, town and field sets, 5 lights, 11 sounds.
- First test Short: `projects/bell_town` (plan also in `examples/`).

Characters rebuilt (same day, after the user approved the test and asked for finer characters)
- Bodies are the R15 rig by MrXen0. Free for commercial and other use, not to be sold; its script may not be passed on. So `library/rig/r15.blend` stays out of git and `setup/import_rig.py` rebuilds it from the user's download, without the script and with a full paint layout.
- 27 faces, 19 outfits, 14 hair styles (plus the sculpted ones), 8 painted skins, 39 acts, 18 characters, all data or small functions: `characters.md`. Restyled as anime / chibi with streetwear after the user sent reference pictures: `face.py`, `hair.py`. Second skill `roblox-skin` paints new looks.
- Originality gate: `originality.md`, `library/stories.json`; make.py refuses a final video without a clear verdict (`--test` for private tests).
- The bell story's rule is taken (10 of the first 20 YouTube results). Use it for tests only.

Second look pass (2026-12-23, after the user sent two more Shorts)
- Camera travels between framings inside a shot (`cam.then`), motion blur on, moments can be tied to spoken words (`"@word"`).
- Faces redrawn (flat lid, dark iris), hair rebuilt with volume and baked shade, cloth folds and weave painted on all outfits.
- v6 and v7 measured in `style-study.md`. Rules on real Marketplace items: `roblox-items.md`.
- Test: `projects/bell_flow` (same words as bell_town, 9 shots instead of 17). Private test only.

Third look pass (same day: the user disliked that hair and those faces, and sent examples)
- `hair.py` rewritten: low-poly shells with cut edges and a few spikes, no strands or texture. All 14 styles and their options kept.
- `face.py` redrawn: no color, black eyes, one white dot. All 22 faces and 6 eye shapes kept; `eyes` color removed from the cast.
- Camera, blur and cloth untouched. Same test, rendered again: `projects/bell_flow`.

Picture faces (2026-12-23; the user asked for finished face images that are swapped, and made the eye sheets in ChatGPT)
- Now the default for 17 of 18 characters. `art/sheets/eyes.webp` -> `scripts/cutfaces.py` -> `art/eyes/` (30 pairs, brows separate) -> `scripts/pictures.py` + `art/faces.json` -> `art/faces/<set>/` (54 faces, each with blink and talk). How to use and extend: `characters.md`.
- Repaired from the sheet: gold 13 and 14 had black irises (not used as eyes on that side); shocked eyes, smiling shut eyes, tears, sweat, blush and mouths are ours.
- `sheets/gold1.webp`, `dark1.webp`: the user's two earlier sheets, not used.
- Checked in stills only (all faces, ten characters, every camera stop of the bell story in `projects/face_test`). Not yet seen in motion: blinking, talking, switching.

Sculpted hair (2026-12-23, from the user's reference pictures)
- `library/hair/`: `windswept`, `loopbuns`, `longwaves`, `ashswirl`, `slickback`, `choppy`, `sidepart` and `flipbob`, built by script, saved as reusable .blend files, and selectable as hair styles. Details: `characters.md`. Worn by 8 of the cast.
- New ones: the `roblox-hair` skill, with `scripts/hairlab.py` (look, save, show). Every `library/hair/build_<name>.py` is a style by itself.

New hair and picture faces together (2026-12-24)
- `projects/bell_hair`: the bell test again, all 8 sculpted hairs on 8 people, through the new top-level `looks` in the plan (`plan-format.md`). The user approved them: they are now the cast's own hair in `cast.json`, without the mayor's top hat, the farmer's straw hat and the smith's beard. `projects/bell_flow` is the version before.
- Found in that test and fixed: in animation every face picture of a character switched on in its first frame (open eyes and moving mouth over a shut-eyed face), and faces stayed in the air after a vanish.

First full video: The Yellow House (2026-12-24)
- `projects/yellow_house` (not in git): approved script, recorded voice (269 wpm, 117 s), 60 shots. `shots.py` there writes `plan.json`; edit that, not the plan. Stills for approval in its `stills/`.
- New for it: `scripts/sets.py` (striped houses, fire, smoke, water, keepsake box, two rooms), 10 acts, carrying another person (`ride`), Dad. Options: `plan-format.md`.
- Finished: `projects/yellow_house/yellow_house.mp4` (117 s, 1080x1920, -16 LUFS). 3,515 frames took 49 minutes. Credits: 1,030 voice, 110 for six sounds. Checked: two frames a second of the whole clip, no black, frozen or silent stretch; voice at least 9 dB above the rest. Nobody has listened to the mix yet but the user.

Second full video: The Only One Who Believes (2026-12-24)
- `projects/unpaid` (not in git), a comedy from the user's sentence "In this town, no one believes in aliens except for me". 57 shots, 107 s, 265 wpm. Edit its `shots.py`, not the plan.
- False ending: the tape shows Otis asleep, mowing the crop circles himself. Real one: he owns no mower; a visitor hands it to him. The visitor also hides in shots 0, 7, 21, 24 and at the party (43).
- Originality: clear. Closest found: a Short where a man makes the circles knowingly, with a plank. "Everyone is an alien" and "he was the alien" are taken.
- New for it: `cow`, `mower`, `foilhat`, `wheat`, `board`, `number`, `bin`, `camera`, `screen`, `saucer`, `sandwich`, `cake`, `bunting`, `glow`; acts `mow`, `roost`; light and fx `tape`, fx `confetti`, place `farm`; Otis, June, Mr. Grubb, the visitor; sounds `mower`, `moo`, `rewind`.
- Finished: `projects/unpaid/unpaid.mp4` (1080x1920, -16 LUFS). 3,218 frames took 41 minutes. Credits: 921 voice, 70 for three sounds. Checked at two frames a second: no black, frozen or silent stretch; voice at least 6 dB above the rest, 17 typical. Nobody has listened to the mix yet.

Version 2 of it, "Except for One" (2026-12-25), is in `projects/circles` (not in git): 64 shots, 113 s, 265 wpm. The user found "I'm unpaid" unclear and the day-count sign on-the-nose, so the script was rewritten and approved ("Yes, go ahead"). Rule: aliens take whatever is inside a circle; twist: asleep, Otis was hiding every circle in town. Voice recorded, `--draft` and `--motion` checked, stills (`stills1-4.jpg`) and a rough `preview.mp4` (8 pictures a shot + voice) shown to the user. The user approved ("Yes, render it"); finished as `except_for_one.mp4` (49 min to render) and sent. Waiting for their notes. Edit its `shots.py`, which refuses any change to the approved words. Version 1 stays as `projects/unpaid/unpaid.mp4`.

Third video, "The Fake Santa" (2026-12-25): `projects/fake_santa/script.txt` + `originality.json` (clear). Rule: Santa is a fake and only Theo notices. Twist: the real Santa came seven years ago because of Theo's letter, and was caught. Script approved after the ending was made clearer (Dad now says "There's no Santa"; only Theo still believes), voice recorded (1,286 credits, 145 s). 65 shots in its `shots.py`, which refuses changed words; `--draft`, `--hands`, `--motion` checked. Stills with the words (`sheets.py` makes `stills*.jpg`) and `preview.mp4` shown to the user, who asked to see lighting before anything final: that comes before every full render. Their five notes on that preview (crossed arms, truck into a house, camera leaving the speaker, string through the hat, mouths under the narrator) are fixed, turned into rules and measured by `scripts/watch.py`; now 66 shots. Older plans (`circles`, `unpaid`, `yellow_house`) were made before the speech rule: give their quotes a `talk` or `offscreen` before rendering them again. The user approved the second preview ("Yes, render it"); finished as `projects/fake_santa/fake_santa.mp4` (147 s, 1080x1920, -16 LUFS, 4,419 frames in 56 minutes) and sent. No black, frozen or silent stretch. Nobody has listened to the mix yet. Waiting for their notes. No Christmas sounds bought (sleigh bells, engine, skid): offer, ask first. Library originals were not committed; nothing from this video is.

Next
1. The user's notes on The Yellow House and The Only One Who Believes, then title and description for the uploads (the user uploads).
2. Nothing from either video is committed; each push needs the user's yes.

## Narrator (chosen 2026-12-23)
- ElevenLabs Adam, model `eleven_v3`, 1.3x tape-style speed-up (+4.5 semitones), pauses capped at 0.12 s, 265 wpm. These are the defaults of `scripts/voice.py`.
- Output: 48 kHz WAV at about -17 LUFS plus word timings for captions and cuts. Takes are cached in `.cache/voice`.
- Measured pitch: median 198 Hz, middle range 149-250 Hz; references are 188-222 Hz.
- Cost seen in one test: 94 credits for 235 characters (0.4 per character). Starter plan: 30,000 credits a month.
- Key lives in `.env` (git-ignored); it has limited permissions, so remaining credits cannot be read. Never print it.
- Rejected: Kokoro voices.

Music (2026-12-24, settled: eerie, see below): four original loops made with `scripts/music.py` (1,000 credits; newest is `synth`, 20 s, 96 BPM, made after the user asked for a synth melody) are in `projects/yellow_house/music/` (dreamy 19.2 s, eerie 14.4 s, warm_sad 9.6 s; `*_loop.mp3` to use, `listen_*.mp3` to audition). To use another one, copy it to `library/sounds/music_<name>.mp3`, add it to `index.json` with its prompt, set `music` in `shots.py`, and run make.py (sound only, no shots change).

Update 2026-12-24: the user chose **eerie** to try on the video. `yellow_house.mp4` now uses it start to end (`library/sounds/music_eerie.mp3`); the version with the first music is `yellow_house_old_music.mp4`. To change only the sound: edit `music` in `shots.py`, run it, then `make.py projects/yellow_house --redo ""` (about 2 minutes, frames are reused).

Later the same day, the user's notes: the invitation is now a card in front of Milo's hands (shots 8 and 9) and the final hug is now Milo on Dad's shoulder (shot 59). `scripts/people.py` and `sets.py` changed, so use `--redo <shots>` for further edits, or everything renders again.

Held items (2026-12-24, asked for by the user): `scripts/held.py` checks them, `people.GRIP` and `sets.in_hands` place them. Thirteen shots of The Yellow House were rendered again with it (8, 9, 23, 24, 25, 29, 30, 35, 45, 46, 51, 55, 58).
