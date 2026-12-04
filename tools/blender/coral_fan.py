# PediatricVR - Fan coral (static, budget <= 1,500 triangles). ~0.6 m tall, pivot at the bottom centre.
# Flat lace-like fan (thick ribs + double-sided lace panels + rim) in the X/Z plane, short stalk on the seabed.
# Usage: blender -b --factory-startup -P coral_fan.py -- <out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_helpers as eh  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT, PREVIEW = eh.parse_args()
RIBS, SPAN, WIDTH_SCALE = 9, math.radians(52), 0.80    # rib count, half opening angle, x squash
R_FAN, BASE_Z = 0.52, 0.08                              # fan radius from its root, root height
BANDS = [0.12, 0.21, 0.30, 0.39, 0.46, 0.52]                        # radii of the lace rungs
COL, ALT = "coral_purple", "coral_purple"

pc.reset_scene()
mb = pc.MeshBuilder()
root = Vector((0, 0, BASE_Z))


def at(r, ang):
    """Point on the fan; the fan bends gently towards -Y (a shallow cup)."""
    return root + Vector((r * math.sin(ang) * WIDTH_SCALE, -0.03 * (r / R_FAN) ** 2, r * math.cos(ang)))


angles = [-SPAN + 2 * SPAN * i / (RIBS - 1) for i in range(RIBS)]

# stalk with a flared foot
eh.tube(mb, [Vector((0, 0, 0)), Vector((0, 0, 0.02)), Vector((0, 0, 0.05)), root + Vector((0, 0, 0.01))],
        [0.045, 0.030, 0.026, 0.024], seg=8, colour=COL, cap_start=COL, cap_len=0.2)

# thick ribs: round tubes with rounded ends
for a in angles:
    rs = [0.0, 0.13, 0.26, 0.39, 0.46, R_FAN]
    pts = [at(r, a) for r in rs]
    rad = [0.026, 0.020, 0.016, 0.014, 0.012, 0.010]
    tip = (pts[-1] - pts[-2]).normalized()
    pts += [pts[-1] + tip * 0.008]
    rad += [0.006]
    eh.tube(mb, pts, rad, seg=6, colour=COL, cap_end=COL, cap_len=0.7)

# rim: a rung (thin tube) at the outer radius and at the middle radii; lace panels between ribs
for ri, r in enumerate(BANDS):
    if ri in (2, 4):                      # two thin rungs; the rest are lace panels
        pts = [at(r, a) for a in [-SPAN + 2 * SPAN * k / 12 for k in range(13)]]
        eh.tube(mb, pts, [0.007] * len(pts), seg=5, colour=COL, cap_start=COL, cap_end=COL, cap_len=0.3)
for i in range(RIBS - 1):
    for k in range(len(BANDS) - 1):
        r0, r1 = BANDS[k], BANDS[k + 1]
        if (i + k) % 2 == 0:             # checkerboard: every second cell is a hole -> lace look
            continue
        a0, a1 = angles[i], angles[i + 1]
        eh.panel(mb, at(r0, a0), at(r0, a1), at(r1, a1), at(r1, a0), COL)

eh.ground(mb)
eh.scale(mb, 0.60 / max(v.co.z for v in mb.bm.verts))        # exactly 0.6 m tall
obj = mb.to_object("CoralFan")
eh.finish(obj, "CoralFan", OUT, PREVIEW, preview_size=1.2)
