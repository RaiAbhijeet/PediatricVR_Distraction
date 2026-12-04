# PediatricVR — Friendly whale (large animal, budget <= 3000 triangles, length about 3 m).
# Round cartoon whale: big blunt head, white grooved belly, long white-edged flippers, slow tail beat.
# Usage: blender -b --factory-startup -P whale.py -- <unity_out_dir> [<preview_dir>]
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
SCALE, SEG = 0.9, 20
# (x, half_width, half_height, z_centre): tail end .. nose. Fat round body, blunt rounded head.
TABLE = [(-1.50, 0.030, 0.040, 0.06), (-1.35, 0.060, 0.075, 0.05), (-1.10, 0.130, 0.150, 0.04),
         (-0.80, 0.240, 0.270, 0.02), (-0.40, 0.360, 0.380, 0.00), (0.00, 0.420, 0.440, 0.00),
         (0.40, 0.440, 0.450, 0.00), (0.80, 0.420, 0.425, 0.00), (1.10, 0.360, 0.365, 0.00),
         (1.30, 0.270, 0.275, 0.00), (1.42, 0.170, 0.180, 0.00), (1.48, 0.075, 0.080, 0.00),
         (1.50, 0.012, 0.012, 0.00)]
XS = [-1.50, -1.42, -1.32, -1.20, -1.05, -0.88, -0.70, -0.50, -0.30, -0.10, 0.10, 0.30, 0.50, 0.70,
      0.88, 1.04, 1.18, 1.30, 1.39, 1.45, 1.49, 1.50]
PLEAT_FROM, PLEAT_TO = -0.30, 1.30         # grooved throat/belly between these x values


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
    return max(out[0], 0.006), max(out[1], 0.006), out[2]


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

sections = [(x,) + table_at(x) for x in XS]
Q = SEG // 4                                # segment index of the back (top) is Q, belly is 3Q


def body_colour(i, s):
    x_mid = (XS[i] + XS[i + 1]) / 2
    if Q - 1 <= s < Q + 1:
        return "navy"                       # darker stripe along the back
    if s <= SEG // 2 or s >= SEG - 1:
        return "blue"                       # sides down to just below the side line
    if PLEAT_FROM <= x_mid <= PLEAT_TO and 2 * Q - 2 < s < 4 * Q - 1 and s % 2 == 0:
        return "grey"                       # belly grooves (thin alternating stripes)
    return "belly"


mb.loft(sections, SEG, body_colour, cap_front="blue", cap_back="blue")

# small rounded dorsal hump far back
db, do = [], []
for k in range(5):
    t = k / 4
    x = -0.55 - 0.30 * t
    _, hh, zc = table_at(x)
    base = Vector((x, 0, zc + hh - 0.03))
    db.append(base)
    do.append(base + Vector((-0.06, 0, 0.02 + 0.09 * math.sin(math.pi * (0.25 + 0.6 * (1 - t))))))
mb.fin(db, do, rim=0.2, colour="navy", rim_colour="navy")

# long pectoral flippers (humpback style), white leading edge, pointing back, out and down
for side in (1, -1):
    pb, po = [], []
    for k in range(5):
        t = k / 4
        base = surface(0.62 - 0.07 * k, side_ang(-40, side), grow=-0.03)
        reach = 0.25 + 0.75 * (1 - t) ** 0.7
        pb.append(base)
        po.append(base + Vector((-0.50 * reach, side * 0.85 * reach, -0.30 * reach)))
    mb.fin(pb, po, rim=0.22, colour="blue", rim_colour="belly")

# tail flukes: wide, horizontal, swept back
for side in (1, -1):
    le, te = [], []
    for s in (0.0, 0.25, 0.5, 0.75, 0.9, 1.0):
        le.append(Vector((-1.42 - 0.28 * s ** 1.4, side * 0.78 * s, 0.06)))
        te.append(Vector((-1.75 - 0.12 * s ** 1.2 + 0.08 * math.sin(math.pi * s), side * 0.78 * s, 0.06)))
    mb.fin(le, te, rim=0.25, colour="blue", rim_colour="navy")

# friendly smile: long dark line from the nose back along the lower head, curling up at the end
for side in (1, -1):
    lo, hi = [], []
    for k in range(11):
        t = k / 10
        x = 1.47 - 0.62 * t
        a = -24 + 4 * t + 26 * t ** 3.0
        hh = table_at(x)[1]
        da = math.degrees(0.010 / max(hh, 0.05))
        lo.append(bm.verts.new(surface(x, side_ang(a - da, side), grow=0.004)))
        hi.append(bm.verts.new(surface(x, side_ang(a + da, side), grow=0.004)))
    for k in range(10):
        outward_face(mb, (lo[k], lo[k + 1], hi[k + 1], hi[k]), "navy", Vector((0, side, 0)))

# eyes: big and friendly, with a shine dot, just above the end of the smile
for side in (1, -1):
    c = surface(0.80, side_ang(12, side), grow=-0.02)
    mb.sphere(c, 0.065, "eye", segs=10, rings=6)
    mb.sphere(c + Vector((0.022, side * 0.048, 0.026)), 0.017, "shine", segs=6, rings=4)

for v in bm.verts:
    v.co *= SCALE
mb.rotate_nose_to_plus_y()
whale = mb.to_object("Whale")

# nose at y = +1.50, flukes end at y = -1.87 (design metres); slow up-and-down tail beat
pc.add_swim_rig(whale, joints_y=[y * SCALE for y in (1.55, 0.70, 0.0, -0.70, -1.30, -1.90)],
                amplitudes_deg=[1.0, 1.5, 3.0, 5.5, 8.0], phase_step=0.8, seconds=3.0, axis="X")

pc.add_eye_bones(whale, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = whale.dimensions
print(f"CREATURE|Whale|tris={pc.triangle_count(whale)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "Whale.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "Whale_preview.png"), size=3.1)
print("DONE|Whale")
