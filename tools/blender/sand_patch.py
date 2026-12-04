# PediatricVR - Sand patch (static seabed piece the reef props stand on, budget <= 1500 triangles).
# About 15 m across: a nearly flat plateau 0.12 m high with gentle dunes, sloping down to the rim.
# Big enough to lie under the seated child and reach well out in front of them.
# Pivot at the bottom centre. Props are placed on the plateau at PLATEAU_TOP (see GeneratedCreaturesTool).
# Usage: blender -b --factory-startup -P sand_patch.py -- <out_dir> [<preview_dir>]
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_helpers as eh  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT, PREVIEW = eh.parse_args()
rng = random.Random(11)                     # fixed seed: same patch every run
RADIUS, PLATEAU, PLATEAU_TOP = 7.5, 5.85, 0.12
RINGS, SEG = 14, 40


def radius_at(ang):
    """Slightly irregular outline so the patch does not look like a perfect disc."""
    return RADIUS * (1.0 + 0.06 * math.sin(3 * ang + 0.7) + 0.04 * math.sin(5 * ang + 2.1))


def height(r_frac, ang, x, y):
    if r_frac <= PLATEAU / RADIUS:
        dune = 0.025 * math.sin(0.6 * x + 0.4) * math.cos(0.45 * y) + 0.012 * math.sin(1.0 * y + 0.35 * x)
        return PLATEAU_TOP + dune
    k = (r_frac - PLATEAU / RADIUS) / (1.0 - PLATEAU / RADIUS)     # 0 at the plateau edge, 1 at the rim
    return PLATEAU_TOP * (1.0 - k * k * (3 - 2 * k))


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm

centre = bm.verts.new(Vector((0, 0, height(0, 0, 0, 0))))
rings = []
for i in range(1, RINGS + 1):
    f = i / RINGS
    ring = []
    for s in range(SEG):
        ang = 2 * math.pi * (s + (0.5 if i % 2 else 0.0)) / SEG
        r = radius_at(ang) * f
        x, y = math.cos(ang) * r, math.sin(ang) * r
        ring.append(bm.verts.new(Vector((x, y, height(f, ang, x, y) + rng.uniform(-0.004, 0.004) * (f < 1)))))
    rings.append(ring)

for s in range(SEG):
    mb.face((centre, rings[0][s], rings[0][(s + 1) % SEG]), "sand", smooth=True)
for i in range(RINGS - 1):
    a, b = rings[i], rings[i + 1]
    for s in range(SEG):
        n = (s + 1) % SEG
        mb.face((a[s], b[s], b[n], a[n]), "sand", smooth=True)

# underside: flat fan, so the patch also looks closed from below
bottom = bm.verts.new(Vector((0, 0, 0)))
for s in range(SEG):
    mb.face((bottom, rings[-1][(s + 1) % SEG], rings[-1][s]), "sand", smooth=False)

eh.ground(mb)
obj = mb.to_object("SandPatch")
eh.finish(obj, "SandPatch", OUT, PREVIEW, preview_size=15.0, exposure=-1.6)
