# Handoff (updated 2026-12-23)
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

Next
1. Full-length video (110-160 s) from a new weird-town idea that passes the originality check.

## Narrator (chosen 2026-12-23)
- ElevenLabs Adam, model `eleven_v3`, 1.3x tape-style speed-up (+4.5 semitones), pauses capped at 0.12 s, 265 wpm. These are the defaults of `scripts/voice.py`.
- Output: 48 kHz WAV at about -17 LUFS plus word timings for captions and cuts. Takes are cached in `.cache/voice`.
- Measured pitch: median 198 Hz, middle range 149-250 Hz; references are 188-222 Hz.
- Cost seen in one test: 94 credits for 235 characters (0.4 per character). Starter plan: 30,000 credits a month.
- Key lives in `.env` (git-ignored); it has limited permissions, so remaining credits cannot be read. Never print it.
- Rejected: Kokoro voices.
