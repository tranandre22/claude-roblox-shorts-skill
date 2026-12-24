"""Turn the downloaded R15 rig into library/rig/r15.blend, with a paint layout (one time per computer).

  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec <rig.blend> -P setup/import_rig.py

Rig: "Roblox Blocky R15 RIG" by MrXen0, free at https://mrxen0.gumroad.com/l/xrdqsb (videos may be commercial;
the rig itself must not be sold, and its script must not be passed on). So the .blend stays out of git and the script is left behind.
"""
import json
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "library", "rig")
BODY, HEAD, PAD, WIDE = 240, 600, 6, 4096  # texture pixels per rig unit; the head gets more because close-ups show it
# side: (axis pointing at the viewer, its sign, viewer's right as (axis, sign), viewer's up as (axis, sign)); the rig faces +Y
SIDES = {"front": (1, 1, (0, -1), (2, 1)), "back": (1, -1, (0, 1), (2, 1)), "right": (0, 1, (1, 1), (2, 1)),
         "left": (0, -1, (1, -1), (2, 1)), "top": (2, 1, (0, -1), (1, -1)), "bottom": (2, -1, (0, -1), (1, 1))}

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
parts = [o for o in arm.children if o.type == "MESH"]
arm.animation_data.action = None
for b in arm.pose.bones:
    b.location, b.rotation_euler, b.rotation_quaternion, b.scale = (0, 0, 0), (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)

panels = []
for o in parts:
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    lo, hi = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
    for side, (_, _, (ra, rs), (ua, us)) in SIDES.items():
        d = HEAD if o.name == "Head" else BODY
        panels.append({"part": o.name, "side": side, "ppu": d,
                       "u": sorted((lo[ra] * rs, hi[ra] * rs)), "v": sorted((lo[ua] * us, hi[ua] * us))})
for p in panels:
    p["w"], p["h"] = (round((p[k][1] - p[k][0]) * p["ppu"]) for k in "uv")
x = y = row = 0
for p in sorted(panels, key=lambda p: (-p["h"], -p["w"], p["part"], p["side"])):
    if x + p["w"] + 2 * PAD > WIDE:
        x, y, row = 0, y + row, 0
    p["x"], p["y"] = x + PAD, y + PAD  # from the top left
    x, row = x + p["w"] + 2 * PAD, max(row, p["h"] + 2 * PAD)
high = -(-(y + row) // 64) * 64
spot = {(p["part"], p["side"]): p for p in panels}

for o in parts:
    me = o.data
    uv = me.uv_layers.get("Paint") or me.uv_layers.new(name="Paint")
    rot = o.matrix_world.to_3x3()
    for f in me.polygons:
        n = rot @ f.normal
        side = max(SIDES, key=lambda s: n[SIDES[s][0]] * SIDES[s][1] - (.02 if s in ("top", "bottom") else 0))
        p, (_, _, (ra, rs), (ua, us)) = spot[o.name, side], SIDES[side]
        for i in f.loop_indices:
            q = o.matrix_world @ me.vertices[me.loops[i].vertex_index].co
            u, v = q[ra] * rs - p["u"][0], q[ua] * us - p["v"][0]
            uv.data[i].uv = ((p["x"] + u * p["ppu"]) / WIDE, 1 - (p["y"] + p["h"] - v * p["ppu"]) / high)
    me.uv_layers.active = uv
    uv.active_render = True
    me.materials.clear()

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "layout.json"), "w") as f:
    json.dump({"size": [WIDE, high], "pad": PAD, "panels": panels}, f, indent=0)
shapes = {b.custom_shape for b in arm.pose.bones if b.custom_shape}
bpy.data.libraries.write(os.path.join(OUT, "r15.blend"), {arm, *parts, *shapes}, compress=True)
print("RIG OK", len(parts), "parts,", len(panels), "panels,", WIDE, "x", high)
