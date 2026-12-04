# PediatricVR - Starfish (static, budget <= 400 triangles). ~0.25 m across, pivot at the bottom centre.
# Usage: blender -b --factory-startup -P starfish.py -- <out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_helpers as eh  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT, PREVIEW = eh.parse_args()
R, H = 0.125, 0.036            # radius to arm tip, centre thickness (m)
ARMS, PER_ARM = 5, 6
SEG = ARMS * PER_ARM
RHO = [0.30, 0.58, 0.82, 1.00]               # ring radii as a fraction of the arm outline
HGT = [1.00, 0.90, 0.66, 0.30]               # ring heights as a fraction of H


def outline(theta):
    """Radius of the star outline: round arms, soft valleys (theta = 0 is an arm tip)."""
    c = (math.cos(ARMS * theta) + 1) / 2
    return R * (0.46 + 0.54 * c ** 0.40), c


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm
centre = bm.verts.new(Vector((0, 0, H * 1.08)))
rings = []
for k, (rho, hf) in enumerate(zip(RHO, HGT)):
    ring = []
    for s in range(SEG):
        th = 2 * math.pi * s / SEG
        r, c = outline(th)
        z = H * hf * (0.78 + 0.22 * c)                  # arms are a little lower towards the valleys
        ring.append(bm.verts.new(Vector((math.cos(th) * r * rho, math.sin(th) * r * rho, z))))
    rings.append(ring)
base = []
for s in range(SEG):                                    # bottom ring, slightly smaller, flat on z = 0
    th = 2 * math.pi * s / SEG
    r, _ = outline(th)
    base.append(bm.verts.new(Vector((math.cos(th) * r * 0.97, math.sin(th) * r * 0.97, 0.0))))


def stripe(s):
    """Darker stripe down the middle of every arm (segments s centred on the arm tip)."""
    return (s % PER_ARM) in (PER_ARM // 2 - 1, PER_ARM // 2)


for s in range(SEG):
    n = (s + 1) % SEG
    # segment s spans angle s..s+1; arm tips sit at multiples of PER_ARM, so shift the stripe test by half a segment
    mb.face((centre, rings[0][n], rings[0][s]), "star_red", smooth=True)
    for k in range(len(rings) - 1):
        col = "star_red" if (stripe((s - PER_ARM // 2) % SEG) and k < 2) else "star_orange"
        mb.face((rings[k][s], rings[k][n], rings[k + 1][n], rings[k + 1][s]), col, smooth=True)
    mb.face((rings[-1][s], rings[-1][n], base[n], base[s]), "star_orange", smooth=True)
bottom = bm.faces.new(list(reversed(base)))
mb.paint(bottom, "star_orange")

eh.ground(mb)
obj = mb.to_object("Starfish")
eh.finish(obj, "Starfish", OUT, PREVIEW, preview_size=0.25)
