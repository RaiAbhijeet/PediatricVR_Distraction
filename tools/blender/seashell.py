# PediatricVR - Seashell (static scallop, budget <= 400 triangles). ~0.12 m wide, pivot at the bottom centre.
# Usage: blender -b --factory-startup -P seashell.py -- <out_dir> [<preview_dir>]
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import env_helpers as eh  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT, PREVIEW = eh.parse_args()
L, H = 0.075, 0.030            # radius from the hinge, dome height (m); scaled to 0.12 m wide at the end
SPAN = math.radians(66)        # half opening angle of the fan
NA, NR = 18, 6                 # angular segments (10 ridges, 9 grooves), radial rings

pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm


def top_point(s, j):
    """Dome over the fan; it falls to z = 0 at the rim and at both sides, so there is no vertical wall."""
    u = (j / NA) * 2 - 1
    ridge = j % 2 == 0
    round_edge = 0.78 + 0.22 * math.cos(u * math.pi / 2)        # longer in the middle -> round scallop outline
    r = L * s * round_edge * (1.0 if ridge or s < 1.0 else 0.91)  # grooves end a little earlier: scalloped edge
    phi = u * SPAN
    shape = math.cos(u * math.pi / 2) ** 0.6 if abs(u) < 1 else 0.0
    z = shape * (H * math.sin(math.pi * s ** 0.85) + 0.0045 * s * math.sin(math.pi * s) * (1 if ridge else -1))
    return Vector((r * math.cos(phi), r * math.sin(phi), max(z, 0.0) if s < 1 else 0.0))


hinge = bm.verts.new(Vector((0, 0, 0)))
grid = [[bm.verts.new(top_point(i / NR, j)) for j in range(NA + 1)] for i in range(1, NR + 1)]
for j in range(NA):
    col = "shell_pink" if j % 2 == 0 else "shell_cream"        # ridge flank pink, groove flank cream
    mb.face((hinge, grid[0][j + 1], grid[0][j]), col, smooth=True)
    for i in range(NR - 1):
        mb.face((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]), col, smooth=True)

# flat underside on the seabed: the whole outline already lies at z = 0
loop = [hinge] + [grid[i][0] for i in range(NR)] + [grid[NR - 1][j] for j in range(1, NA + 1)]     + [grid[i][NA] for i in range(NR - 2, -1, -1)]
mb.face(tuple(reversed(loop)), "shell_cream", smooth=False)

# two small flat ears at the hinge (double-sided)
for sgn in (1, -1):
    eh.panel(mb, Vector((0.04 * L, sgn * 0.10 * L, 0.002)), Vector((-0.06 * L, sgn * 0.32 * L, 0.002)),
             Vector((0.12 * L, sgn * 0.38 * L, 0.002)), Vector((0.22 * L, sgn * 0.24 * L, 0.002)), "shell_cream")

eh.ground(mb)
width = max(v.co.y for v in bm.verts) - min(v.co.y for v in bm.verts)
eh.scale(mb, 0.12 / width)
eh.ground(mb)
obj = mb.to_object("Seashell")
eh.finish(obj, "Seashell", OUT, PREVIEW, preview_size=0.12, exposure=-2.2)
