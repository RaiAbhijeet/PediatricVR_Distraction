# PediatricVR - Rock (static boulder, budget <= 400 triangles). ~0.8 m wide, pivot at the bottom centre.
# Usage: blender -b --factory-startup -P rock.py -- <out_dir> [<preview_dir>]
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
rng = random.Random(7)                       # fixed seed: same rock every run
SIZE = Vector((0.375, 0.31, 0.24))            # half extents (m) -> 0.8 m wide

pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)          # 320 triangles, smooth shaded
for v in bm.verts:
    d = v.co.normalized()
    bump = (0.20 * math.sin(2.2 * d.x + 1.0) * math.cos(1.3 * d.y)          # gentle low-frequency lumps
            + 0.15 * math.sin(2.6 * d.z + 0.5 + d.x) + 0.09 * math.sin(3.4 * d.y + 1.5 * d.z)
            + rng.uniform(-0.015, 0.015))
    p = d * (1.0 + bump)
    v.co = Vector((p.x * SIZE.x, p.y * SIZE.y, max(p.z * SIZE.z, -0.07)))   # flat bottom

ZMAX = max(v.co.z for v in bm.verts)
patches = []                                                  # 3 dark patches on the upper half
for az in (0.9, 2.9, 4.8):
    el = rng.uniform(0.35, 0.9)
    patches.append(Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))))
for f in bm.faces:
    c = f.calc_center_median()
    d = Vector((c.x / SIZE.x, c.y / SIZE.y, c.z / SIZE.z)).normalized()
    dark = c.z < 0.30 * ZMAX or any(d.dot(p) > 0.86 for p in patches)   # darker lower band + 3 patches
    mb.paint(f, "rock_dark" if dark else "rock")
    f.smooth = True

eh.ground(mb)
obj = mb.to_object("Rock")
eh.finish(obj, "Rock", OUT, PREVIEW, preview_size=0.8, exposure=-1.6)
