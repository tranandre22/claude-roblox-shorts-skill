# plan.json options

Top level: `title`, `rule`, `twist`, `clues` (2+), `shots`, `music` (list of `[name, first shot, last shot]`, using `music_<name>`), optional `music_gain` (dB), `duck` (dB effects and music dip under speech, default 8), `tail` (seconds held after the last word, default 0.8), `voice` (overrides for voice.py).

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

Actor: `at` [x, y], `to` [x, y] (moves there during the shot and faces that way), `turn` degrees (0 = faces camera, + = its left), `look` head turn in degrees, `act`, `face`, `then` [face, when 0-1], `vanish` or `appear` (when 0-1), `scarf` true/false.
- act: idle, talk, freeze, tremble, walk, run, hold, point, sneeze, reach, wave, tense, hug
- face: calm, happy, smile, sad, cry, scared, shock, angry, determined, suspicious, smug, side, closed, sneeze

Camera: `on` actor name or [x, y] (then also set `z`, the height it looks at), `size` huge, wide, full, medium, close, extreme; `height` metres of scene shown top to bottom (overrides size); `angle` degrees around the subject (+ = from its left), `tilt` degrees (+ = looking down, - = from below), `move` push, pull, orbit, slide, rise, still; `speed` % of frame per second (degrees per second for orbit); `shake` 0-1.5.

Space: the town square is about 8 m across from the centre (0, 0); the bell tower is at (0, 13.5), bell at height 9.6. People are 1.9 m tall and 1.1 m wide with arms; stand them 1.2 m or more apart. Negative y is towards an angle-0 camera.
The frame is narrow: visible width is 56% of `height`.
