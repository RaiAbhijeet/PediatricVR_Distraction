# PediatricVR — Dolphin (large animal, budget <= 3000 triangles, length about 1.75 m).
# Usage: blender -b --factory-startup -P dolphin.py -- <unity_out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
PREVIEW = args[1] if len(args) > 1 else None

# Built along +X (nose), Z up, in "design metres"; everything is scaled by SCALE at the end.
SCALE, SEG = 0.88, 20
# (x, half_width, half_height, z_centre): tail end .. beak tip. Melon (forehead) then a rounded beak.
TABLE = [(-0.95, 0.012, 0.020, 0.0), (-0.88, 0.022, 0.032, 0.0), (-0.72, 0.040, 0.062, 0.0),
         (-0.52, 0.085, 0.115, 0.0), (-0.28, 0.140, 0.180, 0.0), (-0.02, 0.170, 0.215, 0.005),
         (0.22, 0.160, 0.200, 0.010), (0.42, 0.135, 0.170, 0.012), (0.55, 0.100, 0.130, 0.015),
         (0.64, 0.072, 0.090, 0.000), (0.72, 0.050, 0.055, -0.030), (0.80, 0.038, 0.040, -0.035),
         (0.865, 0.026, 0.028, -0.036), (0.89, 0.012, 0.014, -0.036)]
XS = [-0.95, -0.90, -0.82, -0.72, -0.61, -0.49, -0.36, -0.22, -0.08, 0.06, 0.20, 0.33, 0.43, 0.52,
      0.60, 0.67, 0.73, 0.79, 0.84, 0.87, 0.89]


def table_at(x):
    """Smooth (Hermite) interpolation of the body table -> (half_width, half_height, z_centre)."""
    xs = [t[0] for t in TABLE]
    x = min(max(x, xs[0]), xs[-1])
    i = 0
    while i < len(TABLE) - 2 and x > xs[i + 1]:
        i += 1
    h = xs[i + 1] - xs[i]
    u = (x - xs[i]) / h

    def slope(j, c):
        a, b = max(j - 1, 0), min(j + 1, len(TABLE) - 1)
        return (TABLE[b][c] - TABLE[a][c]) / (xs[b] - xs[a])

    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    out = []
    for c in (1, 2, 3):
        out.append(h00 * TABLE[i][c] + h10 * slope(i, c) * h + h01 * TABLE[i + 1][c] + h11 * slope(i + 1, c) * h)
    return max(out[0], 0.004), max(out[1], 0.004), out[2]


def surface(x, ang, grow=0.0):
    hw, hh, zc = table_at(x)
    return Vector((x, math.cos(ang) * (hw + grow), zc + math.sin(ang) * (hh + grow)))


def side_ang(a, side):
    """Ring angle on the right (side=1) or left (side=-1) of the body; a = degrees above the side line."""
    return math.radians(a) if side > 0 else math.pi - math.radians(a)


def outward_face(mb, verts, colour, hint):
    """Face whose normal points along `hint` (flips the winding if needed)."""
    n = (verts[1].co - verts[0].co).cross(verts[2].co - verts[0].co)
    return mb.face(verts if n.dot(hint) >= 0 else tuple(reversed(verts)), colour)


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm

# body: grey sides, darker back stripe (top 4 quads), belly colour below the side line
sections = [(x,) + table_at(x) for x in XS]
sections = [(x, hw, hh, zc) for x, hw, hh, zc in sections]


def body_colour(i, s):
    if s >= SEG // 2:
        return "belly"
    return "grey_dark" if SEG // 4 - 2 <= s < SEG // 4 + 2 else "grey"


mb.loft(sections, SEG, body_colour, cap_front="grey", cap_back="grey")

# dorsal fin: swept back
db, do = [], []
for k in range(6):
    t = k / 5
    _, hh, zc = table_at(0.10 - 0.34 * t)
    base = Vector((0.10 - 0.34 * t, 0, zc + hh - 0.02))
    db.append(base)
    do.append(base + Vector((-0.10 - 0.03 * t, 0, 0.03 + 0.19 * (1 - t) ** 0.85)))
mb.fin(db, do, rim=0.2, colour="grey_dark", rim_colour="grey_dark")

# pectoral flippers: sickle paddles low on the sides, tip pointing back, out and down
for side in (1, -1):
    pb, po = [], []
    for k in range(5):
        t = k / 4
        base = surface(0.33 - 0.055 * k, side_ang(-38, side), grow=-0.02)
        reach = 0.22 + 0.78 * (1 - t) ** 0.8
        pb.append(base)
        po.append(base + Vector((-0.20 * reach, side * 0.20 * reach, -0.10 * reach)))
    mb.fin(pb, po, rim=0.25, colour="grey_dark", rim_colour="grey_dark")

# tail flukes: horizontal, swept back; leading edge -> trailing edge strips, one half per side
for side in (1, -1):
    le, te = [], []
    for s in (0.0, 0.25, 0.5, 0.75, 0.9, 1.0):
        le.append(Vector((-0.80 - 0.20 * s ** 1.3, side * 0.34 * s, 0)))
        te.append(Vector((-0.95 - 0.13 * s ** 1.2, side * 0.34 * s, 0)))
    mb.fin(le, te, rim=0.25, colour="grey_dark", rim_colour="grey_dark")

# friendly smile: thin dark line along the beak, curling up at the cheek (no teeth)
for side in (1, -1):
    lo, hi = [], []
    for k in range(9):
        t = k / 8
        x = 0.855 - 0.36 * t
        a = -15 + 32 * t ** 2.2
        hh = table_at(x)[1]
        da = math.degrees(0.0045 / max(hh, 0.03))
        lo.append(bm.verts.new(surface(x, side_ang(a - da, side), grow=0.0025)))
        hi.append(bm.verts.new(surface(x, side_ang(a + da, side), grow=0.0025)))
    for k in range(8):
        outward_face(mb, (lo[k], lo[k + 1], hi[k + 1], hi[k]), "grey_dark", Vector((0, side, 0)))

# eyes: big and friendly, with a shine dot
for side in (1, -1):
    c = surface(0.46, side_ang(24, side), grow=-0.012)
    mb.sphere(c, 0.036, "eye", segs=10, rings=6)
    mb.sphere(c + Vector((0.012, side * 0.026, 0.014)), 0.0095, "shine", segs=6, rings=4)

for v in bm.verts:
    v.co *= SCALE
mb.rotate_nose_to_plus_y()
dolphin = mb.to_object("Dolphin")

# nose at y = +0.78, flukes end at y = -0.95; tail beats up and down
pc.add_swim_rig(dolphin, joints_y=[y * SCALE for y in (0.90, 0.45, 0.0, -0.45, -0.85, -1.20)],
                amplitudes_deg=[2.0, 3.5, 7.0, 11.0, 15.0], phase_step=0.8, seconds=1.8, axis="X")

pc.add_eye_bones(dolphin, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = dolphin.dimensions
print(f"CREATURE|Dolphin|tris={pc.triangle_count(dolphin)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "Dolphin.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "Dolphin_preview.png"), size=1.8)
print("DONE|Dolphin")
