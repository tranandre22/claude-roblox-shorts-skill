---
name: roblox-skin
description: Paint a new skin, outfit or character onto the R15 rig, and show it from all sides. Use when the user asks for a skin, texture, costume, markings, face paint or a new look for a hero, villain or background character, or asks to repaint one.
---

# Paint a character

You write a few paint layers as data; `scripts/paint.py` draws them onto the rig's texture. Run everything from the project folder (the one with `library/`). Options: the "Skins" part of `references/characters.md`.

1. **Reuse first.** Look at `library/skins/`, `library/outfits/outfits.json` and `library/characters/cast.json`. A color change alone is only `colors` in the cast entry.
2. **Pick where it goes.** Marks, materials and body paint that anyone could wear: a new `library/skins/<name>.json`, used with `"body": "<name>"`. Clothes: a new outfit. One person only: `paint` in their cast entry.
3. **Keep the house style** (top of `references/characters.md`): anime / chibi with streetwear shapes. Use the 3D pieces for silhouette (hem, baggy, sneakers, chain) and paint for panels, stitches and one own emblem. Folds, weave and soft shading are added to all clothing automatically; do not paint them.
4. **Paint big shapes first**, then 2-3 details. Hero: 5-15 layers with one symbol tied to the story. Villain: dark base, one hot accent, broken shapes (cracks, flames, scales). Background: 3-5 layers, muted. A detail smaller than 0.1 will not be seen on a phone.
5. **Look.** `.venv/bin/python scripts/preview.py <character>` paints and shows front, three-quarter, side and back. Fix what is hidden by hair, scarf, belt or hands, or lost against the base color. Repaint once or twice, not more.
6. **Show the user** the picture, and add a note to `references/lessons.md` if they correct something.

Rules: original designs only. If the user shows a catalog item or outfit, take the mood, silhouette and palette family, then change the emblem, layout and colors. No brand logos, no real people, no other creators' or games' characters or skins, even when asked for "like X": keep the feeling, change the shapes, colors and symbol. `image` layers only for art the user made or has the right to use.
