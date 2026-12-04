# PediatricVR - helpers shared only by the seabed environment scripts (starfish, coral, seaweed, rock, shell).
# Kept out of pvr_common.py on purpose; candidates to move there are listed in the task report.
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402


def parse_args():
    args = sys.argv[sys.argv.index("--") + 1:]
    return args[0], (args[1] if len(args) > 1 else None)


def tube(mb, pts, radii, seg=8, colour="coral_pink", cap_start=None, cap_end=None, cap_len=0.6, smooth=True):
    """Round tube along a polyline. colour: palette name or fn(i) -> name for the band between ring i and i+1.
    cap_*: palette name to close that end with a cone (length cap_len * end radius), None = open."""
    n = len(pts)
    tans = []
    for i in range(n):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        tans.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(ref).normalized()
    rings = []
    for i in range(n):
        t = tans[i]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        rings.append([mb.bm.verts.new(pts[i] + radii[i] * (math.cos(2 * math.pi * k / seg) * nrm
                                                           + math.sin(2 * math.pi * k / seg) * bi))
                      for k in range(seg)])
    for i in range(n - 1):
        c = colour(i) if callable(colour) else colour
        for k in range(seg):
            m = (k + 1) % seg
            mb.face((rings[i][k], rings[i][m], rings[i + 1][m], rings[i + 1][k]), c, smooth=smooth)
    if cap_end:
        tip = mb.bm.verts.new(pts[-1] + tans[-1] * radii[-1] * cap_len)
        for k in range(seg):
            mb.face((rings[-1][k], rings[-1][(k + 1) % seg], tip), cap_end, smooth=smooth)
    if cap_start:
        tip = mb.bm.verts.new(pts[0] - tans[0] * radii[0] * cap_len)
        for k in range(seg):
            mb.face((rings[0][(k + 1) % seg], rings[0][k], tip), cap_start, smooth=smooth)
    return rings


def panel(mb, p0, p1, p2, p3, colour, smooth=False):
    """Double-sided flat quad (two faces on separate vertices, works with back-face culling)."""
    for flip in (False, True):
        vs = [mb.bm.verts.new(p) for p in (p0, p1, p2, p3)]
        mb.face(tuple(reversed(vs)) if flip else tuple(vs), colour, smooth=smooth)


def ground(mb, centre_xy=True):
    """Move the geometry so the lowest point is z = 0 (seabed contact) and the footprint is centred on the origin."""
    vs = mb.bm.verts
    lo = min(v.co.z for v in vs)
    cx = cy = 0.0
    if centre_xy:
        cx = (min(v.co.x for v in vs) + max(v.co.x for v in vs)) / 2
        cy = (min(v.co.y for v in vs) + max(v.co.y for v in vs)) / 2
    for v in vs:
        v.co -= Vector((cx, cy, lo))


def scale(mb, factor):
    """Uniform scale about the origin."""
    for v in mb.bm.verts:
        v.co *= factor


def finish(obj, name, out_dir, preview_dir, preview_size, frames=None, exposure=-1.2):
    import bpy
    dims = obj.dimensions
    print(f"CREATURE|{name}|tris={pc.triangle_count(obj)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")
    zmin = min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
    print(f"INFO|{name}|min_z={zmin:.4f}")
    os.makedirs(out_dir, exist_ok=True)
    pc.save_palette(out_dir)
    pc.export_fbx(os.path.join(out_dir, name + ".fbx"))
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        bpy.context.scene.view_settings.exposure = exposure     # preview only: palette swatches wash out under the default sun
        kw = {"frames": frames} if frames else {}
        pc.render_previews(os.path.join(preview_dir, name + "_preview.png"), size=preview_size, **kw)
    print(f"DONE|{name}")
