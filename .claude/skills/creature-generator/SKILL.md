---
name: creature-generator
description: Create or change 3D creatures and environment pieces for PediatricVR with the Blender Python generator in tools/blender - style, palette, triangle budgets, rig and swim-loop conventions, preview review, Unity import and EditMode tests. Use before making, changing or reviewing any generated 3D model in this repo.
---
Read `tools/blender/pvr_common.py` first. Every model is a script in `tools/blender/<name>.py`, never a downloaded
or hand-edited file. Blender 5.3: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.

**Style (agreed with the user on the clownfish)**
- Stylised, smooth, rounded low-poly, friendly "animated film" look; calm, never scary (no teeth, no sharp spikes).
- Big friendly eyes with a shine dot on animals (`MeshBuilder.sphere`, colours `eye` + `shine`).
- Colours only from `PALETTE` in `pvr_common.py`. Every face samples exactly one swatch (`MeshBuilder.face`
  / `paint`), so borders stay sharp. Put extra rings exactly on colour borders. No image textures.
- New colours go at the **end** of `PALETTE`; then regenerate every creature (`build_creatures.ps1`), because the
  swatch UVs depend on the palette length.

**Size, direction, budgets** (metres; checked by `Assets/Tests/Editor/GeneratedCreatureTests.cs`)
| Kind | Triangles | Notes |
|---|---|---|
| School fish | ≤ 900 | 0.2–0.3 m, visible in VR |
| Large animal (turtle, dolphin, ray) | ≤ 3,000 | calm sizes, not life-size giants |
| Environment piece | ≤ 1,500 (rocks/shells ≤ 400) | static unless it sways |
- Build with the nose on +X (easiest to write), then `rotate_nose_to_plus_y()`. In Unity it then faces +Z.
- Pivot at the body centre; environment pieces have the pivot at the bottom centre (they sit on the seabed).
- Fins and thin parts: `MeshBuilder.fin` (double-sided by a mirrored copy, works with back-face culling).

**Animation**
- One action per model, named `Swim` (also for swaying plants), a seamless loop of 1–3 s; calm amplitudes.
- Spine bones are named `Spine0` (head) .. `SpineN` (tail): `add_swim_rig(..., axis="Z")` for fish,
  `axis="X"` for up-and-down tails (dolphin). Extra bones (flippers, wings) are added in the creature script
  with their own keyframes in the same `Swim` action. The facing test needs `Spine0` in front of the last spine bone.
- Animals with eyes call `pc.add_eye_bones(obj, mb.eye_indices)` last, after all other bones: it adds `EyeL`/`EyeR`
  (eyes made with `MeshBuilder.sphere(..., "eye")` / `"shine"`), which Unity squashes for the wink. Add the model
  to `GreetStyles` in `GeneratedCreaturesTool.cs` so its prefab gets a `Greeter`.
- Static pieces (rock, shell, starfish, coral) have no rig.

**Workflow**
1. Write `tools/blender/<name>.py` modelled on `clownfish.py` (args: `<out_dir> [<preview_dir>]`, prints
   `CREATURE|<Name>|tris=..|size_m=..` and `DONE|<Name>`).
2. Run it into a scratch folder, open the preview PNG and look at it: shape readable from side and top, colours
   sharp, nothing floating or intersecting badly, animation frames differ. Iterate until it looks right.
3. Check the triangle count and size against the table. Report numbers, not impressions.
4. Integration (main session only; Unity has one owner): `build_creatures.ps1` into `Assets/Models/Generated`,
   add a `Spec` line to `GeneratedCreatureTests.Creatures()`, run the Unity batch setup
   (`GeneratedCreaturesTool.BatchSetupAndPreview`) and the EditMode tests, look at the Unity render.
5. Scene changes are device-visible: hand over with the Quest test checklist from the `quest-vr` skill before
   committing them.

**Don'ts**
- Don't edit `pvr_common.py` from a delegated task; put a needed helper in the creature script (or a
  `<topic>_helpers.py` module, which the build runner skips) and report it.
- Don't write into `Assets/` or start Unity from a delegated task.
- Don't import models from the internet "to save time"; that is why this generator exists.
