# Using real Roblox Marketplace items (checked 2026-12-23; not legal advice)
How others get that look: (a) they record inside Roblox with the items on; or (b) they load an avatar in Studio, right-click it, export as OBJ or glTF, and render in Blender ([steps](https://www.katsbits.com/codex/?p=10600)). Known snags in (b): some creators' items do not export, and layered clothes come out in the pose they were made in ([thread](https://devforum.roblox.com/t/how-to-create-gfx-with-roblox-human-bundles-and-layered-clothes/2585465)).

What the rules say
- Terms effective 2026-05-19 ([copy, PDF pages 30-31 and 50-52](https://ag.ny.gov/sites/default/files/social-media-policy-report/2026-q1q2-roblox-corporation-policy-1.pdf)): items made by users stay their makers' property and are licensed to Roblox. Roblox's IP, which includes those items, may not be used without separate permission from the owner, except as the terms allow.
- The same terms bar classic R6/R15 avatars from off-platform merchandise, films, TV, books or other publications.
- Roblox staff said in 2022 that the brand guidelines do not stop videos with R6/R15 avatars, YouTube ad income included ([post](https://devforum.roblox.com/t/update-to-roblox-licensing-program-brand-guidelines/1843674)). It does not mention exported Marketplace items.
- Not found: a rule that clearly allows exporting someone else's item into Blender for a monetized video. Many creators do it; that is not permission.

So
1. Default: our own hair and clothes, built like Marketplace ones (`scripts/hair.py`, cloth shading in `scripts/paint.py`).
2. Fine to import: items the user made, or whose maker gave written permission or was paid for that use. Keep the message with the project. Keep the files out of git.
3. Not without permission: anything else from the Marketplace.
