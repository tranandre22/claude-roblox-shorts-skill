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

Next
1. Get the user's notes on the test Short, record them in `lessons.md`, fine-tune.
2. Full-length video (110-160 s) from a new weird-town idea.

## Narrator (chosen 2026-12-23)
- ElevenLabs Adam, model `eleven_v3`, 1.3x tape-style speed-up (+4.5 semitones), pauses capped at 0.12 s, 265 wpm. These are the defaults of `scripts/voice.py`.
- Output: 48 kHz WAV at about -17 LUFS plus word timings for captions and cuts. Takes are cached in `.cache/voice`.
- Measured pitch: median 198 Hz, middle range 149-250 Hz; references are 188-222 Hz.
- Cost seen in one test: 94 credits for 235 characters (0.4 per character). Starter plan: 30,000 credits a month.
- Key lives in `.env` (git-ignored); it has limited permissions, so remaining credits cannot be read. Never print it.
- Rejected: Kokoro voices.
