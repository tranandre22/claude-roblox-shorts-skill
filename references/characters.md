# Characters: faces, outfits, skins, hair, acts

Everything here is a library entry picked by name. Look before adding: `scripts/preview.py --cast | --portraits hero mayor happy angry | --faces hero | --hair hero messy | --outfits hero street | --skins hero | --acts hero run jump | <name>` writes a picture to `projects/preview/`.

Every body is the R15 rig in `library/rig/` (setup: `setup/import_rig.py`). Units below: rig units, 5.2 tall, front = +Y.

## House style: anime / chibi, not western cartoon (the user's choice)
- Faces are finished pictures the user made and likes: winged-lash anime eyes in two sets, `gold` (gold irises) and `dark` (charcoal irises, minimal), with small ink mouths. Feeling comes from lids, brows and mouth, plus a tear, blush or sweat drop. Never big rubbery grins.
- Hair is simple and low-poly, but puffy: one or two hollow shells standing well off the head (about 1.5x its width), cut into big uneven pointed teeth, plus a few fat spikes and one loose tuft. One flat color with soft shade. No strands, no strand texture, not many small locks.
- Clothes: streetwear shapes (oversized tops, baggy or cargo trousers, chunky trainers, chains, warmers, headphones, clips) mixed with story costumes.
- Roblox catalog items and other people's avatars are references for the feeling only: no copying of a specific item, no brand names or logos.

## Cast (`library/characters/cast.json`)
| Key | Meaning |
|---|---|
| `skin` | color (eyes are always black) |
| `hair` | [style, color, tie color, options]. Styles: messy, fluffy, short, swept, curtain, wolf, bob, long, ponytail, pigtails, bun, curly, mohawk, bald, and the sculpted ones: windswept, loopbuns, longwaves, ashswirl, slickback, choppy, sidepart, flipbob (see below). Options: `streak` color, `tip` color, `seed` (another arrangement), `volume` (1; .5 flatter, 1.4 huge) |
| `look` | eye shape: sharp, soft (kids), glam (lashes), sweet (kids with lashes), tired (cool or cruel), plain (background people); or your own numbers |
| `size`, `head`, `arms` | overall height (1 = adult), head size (1.2 adult, 1.4 child, 1.55 small child), arm width (0.7 normal, 0.95 strong) |
| `outfit`, `colors` | outfit name; colors replace the outfit's own (`main`, `trim`, `pants`, `shoes`...) |
| `body` | a skin from `library/skins/` painted on top |
| `paint` | extra paint layers for this character only |
| `extras` | extra pieces: `[["scarf", {}], ["cap", {"color": "#..."}]]` |

Read a protagonist from across a phone screen: one strong color, one object that matters to the story, a shape of their own (hair, scarf, hat). Villains: dark main color, one sharp accent, taller, smaller head. Background people: plain outfit, muted colors, no extras.

## 27 faces (`library/faces/art/`)
- basic: calm smile happy laugh grin sad cry worried angry scared shock
- attitude: determined annoyed suspicious smug evil confused deadpan pout flustered playful wink
- special: starstruck hypnotized blank startled asleep
In a plan write just the name (`"face": "smug"`): the character's own set is used (`eyes` in `cast.json`). `"gold/smug"` forces a set. Each face has its own `~blink` and `~talk` picture, swapped in by itself; `eyes: "shut"`, `talk: true`. Faces switch at once, they do not melt; `gaze` does nothing: turn the head with `look`.
New face, no drawing needed: one line in `faces.json`: `"name": [eyes, brows, mouth, extras...]`, then `scripts/pictures.py`. Eyes and brows are pair numbers 01-15 and mix freely; `"08|14"` = left eye from one pair, right from another; `wide` = shocked, `arcs` = smiling shut. Mouths: neutral smile smirk frown pout wavy cat smile_open laugh grin shout gasp grit talk. Extras: tears sweat blush sparkle. A set's own version of a face goes under `sets`.
New eyes: a sheet with a flat skin-colored background and a dark number tag under each pair, saved in `art/sheets/`, then `scripts/cutfaces.py sheet.webp <set>`.
A cast member without `eyes` (ember_king: black skin, dark ink would vanish) gets the older face drawn from numbers in `library/faces/faces.json`; those melt and take `gaze`.

## 19 outfits (`library/outfits/outfits.json`)
- street: hoodie tee jacket street racer grunge pleats techwear cozy
- story: suit dress overalls worker school guard robe explorer cloak pajamas; bare (skin only)
An outfit = default colors + paint layers + 3D pieces. Recolor one with `colors` before making another.
Pieces: tops: hood hem collar lapels buttons jacket cuffs tie bow apron straps plate pads. Legs: belt skirt (`pleats`) cargo baggy warmers hipchain. Feet: shoes sneakers boots. Neck and back: scarf bandana (hides the mouth) chain (`pendant` star moon cross drop) medal cape backpack. Head: beanie (`ears` cat or bear, `patch`) cap tophat crown straw wizard foil (`count` 2 = two stacked) partyhat horns headband headphones clips (`at` [[angle, height, bar star ball heart]]) goggles glasses eyepatch ears beard (`low` .16 leaves the mouth free) moustache. In the hands (any act, the arms adapt): in_hands (`what` box shoe babyshoe bucket ribbon glove letter mower cow sandwich foilhat clipboard (`lines` [[text, size, color]...])), baby (best with `carry`), brush. Worn: medals (`count`), hairbow, straws (bits of wheat), visitor (big eyes, feelers, three fingers); sneakers with `lost`: "Left" and the skin `sock` = one shoe gone. Scarf, cape, headband, bandana ends, tails and long hair swing by themselves.
New hair style: a short function in `scripts/hair.py` built from `shell` (a hollow piece with a cut edge: gap, tip, gap, tip ... as angle and height), `spike`, `flicks`, `puff`, `back` (long, sways), `tail`, `sprout`. Shade is added by itself. Few big pieces beat many small ones.

## Sculpted hair (`library/hair/`)
Worn by the cast since 2026-12-24 (user's choice): hero, sister, mayor, farmer, smith, florist, baker, star_girl. Mayor, farmer and smith wear no hat or beard any more; add one back in a plan with `extras`, e.g. `[["tophat", {"color": "#17121E", "trim": "#7B2335"}]]`.
Finished models made from the user's reference pictures (own designs, not copies), in more detail than the house-style shells. Wear them like any other style: `"hair": ["loopbuns", "#E9D9C0"]`. `streak` colors the darker clumps, `tip` fades the ends into another color (patchy on top of `loopbuns`, whose clumps end at the buns); `seed` and `volume` do nothing.
- `windswept`: short, big layered clumps, flicked tips, parted fringe
- `loopbuns`: center part, wispy fringe, two high buns made of loops (left out under a hat)
- `longwaves`: off-center part, forehead free, wavy tresses over the chest, long layered back; the long parts sway
- `ashswirl`: short and shaggy, clumps fan out from a swirl at the front, tips curl up, two sprouts, pointed neck. Made for a light tip: `["ashswirl", "#1B1B1E", "", {"tip": "#8E8E93"}]`
- `slickback`: lifted off the forehead and combed back into layered points, close undercut with sideburns, one loose forelock. `streak` colors only the undercut
- `choppy`: short textured crop, thick pointed tufts, front standing up off a free forehead, two tufts dropping onto it
- `sidepart`: neat side part, broad smooth clumps swept over the top, darker undercut with long sideburns. `streak` colors only the undercut. Blonde: `#CBA078`
- `flipbob`: round bob to the shoulders, one big swept bang that curls beside the eye and a small one that flicks out, ends rolled into curls, a sprout on the crown (left out under a hat). Pink: `#D8949C`

`<name>.blend` is the model as a Blender asset, with a `_Light` version under 4,000 triangles; `r15_with_<name>.blend` is the rig wearing it. They are not in git: `scripts/hairlab.py save <name>` rebuilds them. To make a new one, use the `roblox-hair` skill (`.claude/skills/roblox-hair/SKILL.md`).

## Skins: painting the rig
A skin is `library/skins/<name>.json`: a note and a list of paint layers, drawn in order straight onto the rig's texture. Ready: freckles, scar, stone, ember, frost, robot, star_mark, painter.
Layer: `{"on": region, "side": side, "shape": shape, "color": "#..."}` plus options.
- on: all, body, head, torso, chest, hips, arms, sleeves, upper arms, forearms, hands, legs, trousers, thighs, shins, feet; one side with `left arm`, `right hand`; or a list
- side: all (default), around (four sides), front, back, left, right, top, bottom, outer, inner; or a list
- shape: fill, rect, oval (`ring` 0-1), line and stitches (`points`), poly (`points`), star (`points` = tips, `inner`), heart, bolt, moon, stripes (`count`, `fill`, `upright`, `lean`), checks, dots, gradient (`from`, `to` heights), text, image (`file`: our own art only), splash, flames (`height`, `count`), cracks (`count`), camo, scales
- options: `at` [x, y] from -1 to 1 seen by someone facing that side (y up); `size` one number for true shapes or [w, h] as shares of the side; `rotate`, `width`, `round`, `opacity`, `both` (also mirrored on the same side), `mirror: false`, `seed`
- colors may be `$main`, `$trim`, `$skin`, `$hair`... from the character's outfit
Face features are drawn on top of the skin. Eyes fill about y -0.4 to 0.05 on the head front, mouth at -0.5; put cheek marks at -0.45 to -0.7 and x 0.2 to 0.55; the hair covers above 0.3.

## 59 acts (`scripts/people.py`)
- stand: idle talk freeze tense crossed hips think shrug look_around hold
- move: walk run sneak trudge jump dance stomp push throw hover
- show: holds a card facing us (`in_hands` letter, with `text`)
- feel: cheer laugh weep tremble cower gasp facepalm hug wave clap bow
- together: shoulder + perch (a child sits on their right shoulder, see `ride`; both faces show, unlike hug, where big bodies merge)
- rescue: carry cradle carried (carried in someone's arms, see `ride`) lie cough flail (runs with arms up) tend (kneels over something)
- light and ring: drift (weightless, with `lift`) ring (hand in hand, in a circle) offer (both hands out) scribe (draws with the `stick` piece, with `spin`) lead led (left / right arm out to hold a hand). Face `joytears`.
- comedy: mow (pushes something while fast asleep) roost (sits and watches a show, leans in)
- winter: saddle (rides, with the `mount` cow or behind someone) scoop (rides and holds a `sack` prop open at the side: put it .92 nearer to the camera) bound (tied up, with `ropelights`) balance (on something that tips) pull (drags a `cart`)
- story: heave (throws a bucket) daub (paints a wall) whisper point reach sneeze kneel sit fall faint conjure
Feet stay planted and steps match the distance travelled. Any act with `to` walks there. Combine two with `then_act`: [act, when 0-1]. `look_at`: another actor's name turns head and chest to them.
New act: a short function returning angles; `hand` = [out, forward, up] puts a hand on a point. Then look at it with `preview.py --acts hero <act>`.

## Added for "The Fake Santa"
Cast: `theo` (12), `theo5` (the same at five), `pip` (little sister), `theodad`, `mrsbell`, `fake` (tracksuit, beard on a red string), `santa` (the real one). Outfits `santa`, `tracksuit`. Pieces for `extras`: `santahat`, `fakebeard` (`tug` moment, `down`, `caught`), `whiskers` (puffy moustache and brows), `belly`, `backsack` (`sneeze`), `ropelights`, `headantlers`, `mount` (the cow under a rider: `antlers`). `in_hands`: `toaster`, `sack`, `note`.
A piece named in a shot's `extras` replaces the character's own piece of that name.
