# PediatricVR - Branching coral (static, budget <= 1,500 triangles). ~0.5 m tall, pivot at the bottom centre.
# Usage: blender -b --factory-startup -P coral_branch.py -- <out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_helpers as eh  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT, PREVIEW = eh.parse_args()
SEG = 8
UP = Vector((0, 0, 1))

pc.reset_scene()
mb = pc.MeshBuilder()


def branch(start, direction, length, r0, r1, steps=4, bend=0.35, foot=False):
    """Curved, tapering branch with a rounded, lighter tip. Returns the points."""
    pts, d, p = [start], direction.normalized(), start.copy()
    for _ in range(steps):
        p = p + d * (length / steps)
        d = (d + UP * bend).normalized()                  # branches curl upwards
        pts.append(p)
    radii = [r0 + (r1 - r0) * (i / steps) ** 0.8 for i in range(steps + 1)]
    if foot:                                              # flared foot on the seabed
        pts.insert(0, start - Vector((0, 0, 0.0)))
        radii.insert(0, r0 * 1.5)
        pts[1] = start + Vector((0, 0, 0.03))
    # rounded tip: two shrinking rings before the cone cap
    end_dir = (pts[-1] - pts[-2]).normalized()
    rt = radii[-1]
    pts += [pts[-1] + end_dir * rt * 0.55, pts[-1] + end_dir * rt * 0.85]
    radii += [rt * 0.85, rt * 0.5]
    n = len(pts)
    eh.tube(mb, pts, radii, seg=SEG, colour=lambda i: "shell_pink" if i >= n - 3 else "coral_pink",
            cap_start="coral_pink" if foot else None, cap_end="shell_pink", cap_len=0.35)
    return pts


def direction(elev_deg, az_deg):
    e, a = math.radians(elev_deg), math.radians(az_deg)
    return Vector((math.sin(e) * math.cos(a), math.sin(e) * math.sin(a), math.cos(e)))


trunk = branch(Vector((0, 0, 0)), direction(4, 20), 0.27, 0.036, 0.026, steps=5, bend=0.10, foot=True)
# side branches leave the trunk at about 45-60 degrees, around the trunk
for idx, az, elev, length, r0 in [(2, 10, 50, 0.20, 0.024), (2, 190, 52, 0.19, 0.024),
                                  (3, 100, 48, 0.17, 0.021), (3, 280, 50, 0.16, 0.021),
                                  (1, 235, 62, 0.13, 0.022), (1, 55, 60, 0.12, 0.022)]:
    p = branch(trunk[idx], direction(elev, az), length, r0, 0.015, steps=4, bend=0.30)
    # a short twig near the end of the first and second branch
    if az in (10, 190):
        branch(p[3], direction(60, az + 70), 0.09, 0.013, 0.010, steps=2, bend=0.3)
branch(trunk[4], direction(32, 330), 0.12, 0.018, 0.012, steps=3, bend=0.3)

eh.ground(mb)
eh.scale(mb, 0.50 / max(v.co.z for v in mb.bm.verts))      # exactly 0.5 m tall
obj = mb.to_object("CoralBranch")
eh.finish(obj, "CoralBranch", OUT, PREVIEW, preview_size=1.0)
