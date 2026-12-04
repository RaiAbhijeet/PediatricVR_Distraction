# PediatricVR - Seaweed (animated sway, budget <= 600 triangles). 5 ribbon blades from one base, ~1.1 m tall.
# Blades are built upright; every blade has its own bone chain Blade<i>_0 .. Blade<i>_<n-1>; one looping action "Swim".
# Usage: blender -b --factory-startup -P seaweed.py -- <out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import env_helpers as eh  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT, PREVIEW = eh.parse_args()
FPS, SECONDS = 24, 3.5                  # 84 frames, seamless loop
ROWS, BONES = 12, 5                     # rows per blade (11 quads + tip), bones per blade
# (height m, half width m, azimuth deg, base offset m, lean m, colour left/right, phase)
BLADES = [(1.10, 0.075, 0, 0.000, 0.16, ("seaweed", "seaweed_light")),
          (0.90, 0.065, 75, 0.030, 0.20, ("seaweed_light", "seaweed")),
          (1.20, 0.075, 150, 0.025, 0.14, ("seaweed", "seaweed_light")),
          (0.80, 0.062, 220, 0.035, 0.22, ("seaweed_light", "seaweed")),
          (1.00, 0.068, 290, 0.030, 0.18, ("seaweed", "seaweed_light"))]

pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm


def half_width(t, w):
    if t > 0.8:                                           # rounded tip
        return w * 0.92 * math.sqrt(max(0.0, 1 - ((t - 0.8) / 0.2) ** 2))
    return w * (0.62 + 0.38 * math.sin(math.pi * 0.5 * min(1, t / 0.45)))


blade_verts = []                                          # per blade: list of (vertex, t) for the weights
for bi, (h, w, az, off, lean, cols) in enumerate(BLADES):
    a = math.radians(az)
    out = Vector((math.cos(a), math.sin(a), 0))           # direction the blade leans
    side = Vector((-math.sin(a), math.cos(a), 0))         # ribbon width direction
    base = out * off
    tracked = []
    for back in (False, True):                            # two sides on separate vertices: double-sided with culling
        rows = []
        for r in range(ROWS):
            t = r / (ROWS - 1)
            c = base + out * (lean * t ** 1.5) + Vector((0, 0, h * t))
            if r == ROWS - 1:
                rows.append((bm.verts.new(c),))
                tracked.append((rows[-1][0], t))
                continue
            hw = half_width(t, w)
            crease = out * 0.006 * math.sin(math.pi * min(1, t * 1.3))      # slight fold along the midrib
            vs = (bm.verts.new(c - side * hw), bm.verts.new(c + crease), bm.verts.new(c + side * hw))
            rows.append(vs)
            tracked += [(v, t) for v in vs]
        for r in range(ROWS - 1):
            for k in range(2):
                if r == ROWS - 2:
                    poly = (rows[r][k], rows[r][k + 1], rows[r + 1][0])      # last band: fan to the tip vertex
                else:
                    poly = (rows[r][k], rows[r][k + 1], rows[r + 1][k + 1], rows[r + 1][k])
                mb.face(tuple(reversed(poly)) if back else poly, cols[k], smooth=True)
    blade_verts.append(tracked)

bm.verts.index_update()
blade_idx = [[(v.index, t) for v, t in tracked] for tracked in blade_verts]
obj = mb.to_object("Seaweed")

# ── rig: one chain per blade ──
arm_data = bpy.data.armatures.new("Seaweed_Rig")
arm = bpy.data.objects.new("Seaweed_Rig", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
chains = []
for bi, (h, w, az, off, lean, cols) in enumerate(BLADES):
    a = math.radians(az)
    out = Vector((math.cos(a), math.sin(a), 0))
    names, parent = [], None
    for j in range(BONES):
        t0, t1 = j / BONES, (j + 1) / BONES
        p = lambda t: out * off + out * (lean * t ** 1.5) + Vector((0, 0, h * t))  # noqa: E731
        b = arm_data.edit_bones.new(f"Blade{bi}_{j}")
        b.head, b.tail, b.roll = p(t0), p(t1), 0.0
        if parent:
            b.parent, b.use_connect = parent, True
        parent = b
        names.append(b.name)
    chains.append(names)
bpy.ops.object.mode_set(mode="OBJECT")

# weights: linear blend between neighbouring bone centres along the blade height
for bi, tracked in enumerate(blade_idx):
    groups = [obj.vertex_groups.new(name=n) for n in chains[bi]]
    centres = [(j + 0.5) / BONES for j in range(BONES)]
    for vi, t in tracked:
        if t <= centres[0]:
            groups[0].add([vi], 1.0, "REPLACE")
        elif t >= centres[-1]:
            groups[-1].add([vi], 1.0, "REPLACE")
        else:
            j = int((t - centres[0]) * BONES)
            k = (t - centres[j]) * BONES
            groups[j].add([vi], 1.0 - k, "REPLACE")
            groups[j + 1].add([vi], k, "REPLACE")
obj.parent = arm
mod = obj.modifiers.new("Armature", "ARMATURE")
mod.object = arm

# calm sway: every bone nods in two axes, phase lag up the blade, loop exactly one period
scene = bpy.context.scene
scene.render.fps = FPS
frames = int(round(SECONDS * FPS))
scene.frame_start, scene.frame_end = 0, frames
arm.animation_data_create()
action = bpy.data.actions.new("Swim")
arm.animation_data.action = action
AMP = [1.5, 2.5, 3.5, 4.5, 5.5]          # degrees per bone, bigger towards the tip
for bi, names in enumerate(chains):
    for j, n in enumerate(names):
        pb = arm.pose.bones[n]
        pb.rotation_mode = "XYZ"
        ph = bi * 1.3 + j * 0.55
        for f in range(0, frames + 1, 4):
            ang = 2 * math.pi * f / frames - ph
            rx = math.radians(AMP[j]) * math.sin(ang)
            rz = math.radians(AMP[j] * 0.6) * math.sin(ang + 1.2 + bi)
            pb.rotation_euler = (rx, 0.0, rz)
            pb.keyframe_insert("rotation_euler", frame=f)

# the preview is centred on the origin, so render with a large frame to include the 1.2 m height
eh.finish(obj, "Seaweed", OUT, PREVIEW, preview_size=2.4, frames=(0, 21, 42, 63))
