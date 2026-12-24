---
name: roblox-hair
description: Sculpt a new 3D hair model from reference pictures, fitted to the Roblox R15 rig, save it to the asset library and show it on one of the cast. Use when the user sends pictures of a hairstyle, asks for a new hair, hairstyle, wig or haircut for a character, or wants one of the library's hairs changed.
---

# Sculpt a hair

You write one small file of numbers, one line per clump of hair. `library/hair/clumps.py` turns it into a mesh and `scripts/hairlab.py` shows, measures and saves it. Run everything from the project folder (the one with `library/`). Do not use the live Blender window: the user may have work open there.

No pictures and no description? Ask for them. Otherwise start; do not ask about details the pictures show.

## 1. Read the pictures
Look at every picture before writing. Note, in one short list:
- **Silhouette:** where it ends (chin, shoulder, chest, hip), how far it stands off the head, what breaks the outline.
- **Part and flow:** where the part is, where the clumps start, which way they fall.
- **Layers from top to bottom,** and how many clumps in each. Count big shapes, not strands.
- **Tips:** pointed, flicked, blunt, curled; another color than the roots? **Face:** how much of forehead and eyes is free.
- **Own touches:** 3 things to change so it is not a copy (side of the part, number and order of clumps, one accent). Tell the user what they are at the end.
Leave out what is not hair (glasses, hats, face). Same person's item, a real person's hair or a named character: take the mood, not the design.

## 2. Start from the closest model
| Copy | For |
|---|---|
| `build_windswept.py` | short, layered, spiky, flicked tips |
| `build_ashswirl.py` | shaggy, everything from one swirl, curled tips in a second color |
| `build_slickback.py` | combed back, forehead free, undercut or shaved sides (`clumps.shave`) |
| `build_choppy.py` | short and textured, many small tufts in rows (one short line per tuft) |
| `build_sidepart.py` | side part, broad combed-over clumps, undercut with sideburns |
| `build_loopbuns.py` | tied up, gathered, buns and loops, neat fringe, mirrored sides |
| `build_flipbob.py` | bob or lob, swept bangs, ends rolled into curls (`curl=`) |
| `build_longwaves.py` | anything past the chin, waves, parts that sway |

Save as `library/hair/build_<name>.py` (one lowercase word, not a style that exists). Change `NAME`, `COLOR` (linear RGB), `SIZE`, `TIP` (a second color the ends fade into; leave it out for one color), the docstring and the `save` path, then rewrite the lines. The file is a wearable style at once; nothing to register.
Places are `(angle, down, lift)`; they and all clump options are explained at the top of `clumps.py` and in `lock`, `loop`, `strand`. Read that file once.

## 3. Shape it
`.venv/bin/python scripts/hairlab.py look <name>` (about 10 s) gives six views and measured checks. Open the picture, compare with the references view by view, list every problem, fix them all in one edit, look again. Usually 3 to 5 rounds. `--clay` shows the shape of very dark or very pale hair.
Order: silhouette and big clumps, then gaps, then tips and accents.

All checks must pass: scalp covered, in the light version too; body free (under 10 points at the shoulders are fine); light version under 4000 triangles; eyes at most about a third covered each, unless the pictures hide an eye.

What went wrong before, and the fix:
- **Dark slits between clumps:** make neighbours overlap (wider or closer), or raise the under-layer (`INSET` down to -.02). Along a part, lay one flat strip under it.
- **Zigzag line where two clumps cross:** they are at the same height. Give them lifts .03 or more apart, upper one on top.
- **Leaf or petal look:** curve the last two points sideways and let `lift` rise, so the tip flicks. Long tresses: `full` 2.5 to 4.
- **Blunt root showing:** start it under another clump (lift -.05 to -.09), or at the part.
- **Row of petals at the neck:** do not add a fringe of short clumps; run the long ones down to their own points.
- **Thin ends that look like horns or antlers:** half width .015 or less, curved the same way, or leave them out.
- **Too poofy (user's words, twice: `slickback` and `sidepart`):** start neat, combed styles flat. They need `SIZE` near (.67, .58), lifts under .1 on top and about .23 of height over the head, not .42.
- **Balloons instead of combed hair:** `bulge` .12 to .15, wide overlap, `ridge` .5, then 3 narrow locks on top with `root` .05 so they grow out of the surface.
- **A loose lock that looks like a worm:** start it inside the hairline, keep it close to the face (lift under .07), two of different length.
- **Top tufts floating like a plate, dark gap under them from behind:** tip lift .15 or less where they cross the crown, and let them end lower at the back.
- **Front row like a picket fence:** fewer and wider tufts, uneven lengths, all leaning 25 to 30 degrees one way.
- **Blonde turns greenish on the cast:** the scripts cut red off at about `C8`; pick a darker, warmer color (`#CBA078`, not `#E2BC8C`).
- **A gap where a part ends at the back:** close the fan with one more clump on each side of the end.
- **Combing does not read (user asked for more strands on `sidepart`):** lay 12 to 15 narrower strands (half width .045 to .06, lift +.02) between the big clumps, along the same sweep, ends uneven. `STRANDS` and `between` in `build_sidepart.py` do it.
- **Very flat hair:** the edge of the head can poke through at the part. Lower `INSET` in steps of .004 until the scalp check passes, no further, or the part fills up and looks bald.
- **Curled ends:** use `curl=(radius, degrees, lean, neck)` on the clump, never points that turn back up. About (.13, 330, 50, .4). Neck .4 makes ribbons, a higher one makes petals.
- **Curls that look like pointed petals:** they roll straight at the viewer. Give them a lean of 50 to 60, left and right side opposite, so the spiral shows.
- **Curls inside the shoulders:** beside the neck (angle 0 and 180) the roll starts at down 1.6 or higher; on the chest the last place needs a lift of about .19 and the lean must turn away from the body.
- **Pale pink turns lilac in the shade:** same cause as blonde; `#D8949C`, not `#F0B4BE`.
- **Ribs across the crown:** lower `bulge` to about .1 there.
- **Jagged seams at the crown:** start the back clumps as a fan, each at its own angle, not all across the same spot.
- **Ends in another color too far up:** `fade` .7 to .8 on long clumps.
- **Waves that look bent:** a point every .4 down, 4 to 10 degrees to each side, never more.
- **Hair past the chin** needs `LONG`, and must pass in front (angle 36-144) or behind (216-324) the shoulders.
- **Parts longer than the shoulders** go after `m.hang(pivot)` so they sway. Put the pivot at their roots, and hide the roots under a layer that stays on the head.

## 4. Save and show
1. `hairlab.py save <name>` writes `<name>.blend` (full and light version, marked as assets), `r15_with_<name>.blend` and `<name>_preview.png`, and tests that the hair follows the head. It must say yes.
2. `hairlab.py show <name> --on <character> --color "#..." [--tip "#..."]` is the small example render: front, side and back on one of the cast. Pick someone who suits it (`library/characters/cast.json`), color from the pictures. Hair with `m.hang` also needs a look in motion: add `--act run`, then `--act bow`.
3. Send the user both pictures. Say what follows the references, what is different, and how to wear it: `"hair": ["<name>", "#..."]`, with a tip color `["<name>", "#...", "", {"tip": "#..."}]`. Do not change anyone's hair in the cast unasked.
4. Add the name with a few words to "Sculpted hair" in `references/characters.md`. If the user corrects something, add it to `references/lessons.md` and, when it is about shape, to the list above.

Rules: similar, never copied. The `.blend` files stay out of git (the scripts rebuild them). The user dislikes many thin strands and painted strand texture: few big shapes, smooth color.
