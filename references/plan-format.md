# plan.json options

Top level: `title`, `rule`, `twist`, `clues` (2+), `shots`, `music` (list of `[name, first shot, last shot]`, using `music_<name>`), `originality` (see [originality.md](originality.md)), optional `music_gain` (dB), `duck` (dB effects and music dip under speech, default 8), `tail` (seconds held after the last word, default 0.8), `voice` (overrides for voice.py), `looks` (a character's look for the whole video, set once: `{"hero": {"hair": ["windswept", "#35211B"]}, "mayor": {"without": ["tophat"]}}`; takes `hair`, `outfit`, `colors`, `body`, `extras`, `without`).

Each shot:
| Key | Meaning |
|---|---|
| `beat` | hook, exposition, rising, climax, resolution |
| `say` | Words spoken in this shot. The narration is all `say` lines joined, so the shot lasts exactly as long as its words. `*word*` colors that caption. `[whispers]`-style voice tags are spoken as directions and not shown. |
| `place` | town (default), field |
| `light` | day, dusk, night, snow, dawn |
| `cast` | `{"hero": {...}}`; use `baker#2` for a second copy |
| `cam` | see below |
| `fx` | snow, motes, bell (bell swings), collapse (town sinks away) |
| `sfx` | list of `[sound, when 0-1 within the shot, volume dB]` |
| `flash` | out (ends white) or in (starts white) |

Actor: `at` [x, y], `to` [x, y] (moves there during the shot and faces that way), `turn` degrees (0 = faces camera, + = its left), `look` head turn in degrees or `look_at` another actor's name, `vanish` or `appear` (when 0-1).
- `act`, then optional `then_act` [act, when 0-1]; `face`, then optional `then` [face, when 0-1], or a list of several
- `gaze` [right, up] -1 to 1 (only faces drawn from numbers); `eyes`: "shut" until the next face; `talk`: true moves the mouth
- `outfit`, `colors`, `body` (skin), `extras`, `without` (list of pieces), `scarf` true/false change the look for this shot
- names: [characters.md](characters.md)

Camera: `on` actor name or [x, y] (then also set `z`, the height it looks at), `size` huge, wide, full, medium, close, extreme; `height` metres of scene shown top to bottom (overrides size); `angle` degrees around the subject (+ = from its left), `tilt` degrees (+ = looking down, - = from below), `move` push, pull, orbit, slide, rise, still; `speed` % of frame per second (degrees per second for orbit); `shake` 0-1.5.

**Moving the camera without a cut** (house style): `then` in `cam` lists more framings, e.g.
`"cam": {"on": "hero", "size": "full", "angle": -30, "then": [{"when": "@mayor", "on": "mayor", "size": "medium", "angle": 18}, {"when": "@But", "how": "glide", "on": "hero", "size": "close", "angle": -14}]}`
- `when`: 0-1, or a spoken word. The camera sets off 0.15 s early to land on it.
- `how`: `whip` (0.37 s, for turning to someone else or a jolt), `glide` (1.1 s, for circling the same person), or seconds.
- Anything left out carries over from the framing before. Same `on` with another `angle` = the camera circles them. Every framing keeps drifting with its own `move` and `speed` (4-8 is enough here).
- Put people who whip to each other 2-3.5 m apart. Motion blur is automatic.

**Timing by word:** wherever a moment 0-1 is asked for (`then`, `then_act`, `vanish`, `appear`, `sfx`, `when`), `"@door"` means the word "door" in this shot; `"@door#2"` its second use.

Space: the town square is about 8 m across from the centre (0, 0); the bell tower is at (0, 13.5), bell at height 9.6. Adults are 1.9 m tall and 1.2 m wide with arms; stand them 1.4 m or more apart. Negative y is towards an angle-0 camera.
The frame is narrow: visible width is 56% of `height`.
