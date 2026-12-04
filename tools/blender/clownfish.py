# PediatricVR — Clownfish (small school fish, budget <= 900 triangles).
# Usage: blender -b --factory-startup -P clownfish.py -- <unity_out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
PREVIEW = args[1] if len(args) > 1 else None

# Body dimensions in metres, built along +X (nose), Z up; turned to +Y at the end.
LENGTH, HALF_H, HALF_W, SEG = 0.20, 0.050, 0.026, 12
PROFILE = [(0.00, 0.20, 0.30), (0.08, 0.24, 0.32), (0.20, 0.50, 0.55), (0.35, 0.80, 0.85),
           (0.50, 0.97, 1.00), (0.62, 1.00, 1.00), (0.74, 0.92, 0.93), (0.84, 0.76, 0.78),
           (0.92, 0.52, 0.56), (0.97, 0.28, 0.32)]
BANDS, BLACK = [(0.05, 0.12), (0.40, 0.52), (0.72, 0.81)], 0.014


def prof(t):
    for (t0, h0, w0), (t1, h1, w1) in zip(PROFILE, PROFILE[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return h0 + (h1 - h0) * k, w0 + (w1 - w0) * k
    return PROFILE[-1][1], PROFILE[-1][2]


def colour_at(t):
    for a, b in BANDS:
        if a <= t <= b:
            return "white"
        if a - BLACK <= t < a or b < t <= b + BLACK:
            return "black"
    return "orange"


def x_of(t):
    return -LENGTH / 2 + t * LENGTH


def surface(t, ang):
    h, w = prof(t)
    return Vector((x_of(t), math.cos(ang) * HALF_W * w, math.sin(ang) * HALF_H * h))


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm

# body rings; extra rings at every band border keep the colour edges crisp
ts = {round(i / 8 * 0.97, 4) for i in range(9)}
for a, b in BANDS:
    ts |= {a - BLACK, a, b, b + BLACK}
ts = sorted(t for t in ts if 0.0 <= t <= 0.97)
rings = [[bm.verts.new(surface(t, 2 * math.pi * s / SEG)) for s in range(SEG)] for t in ts]
for i in range(len(rings) - 1):
    col = colour_at((ts[i] + ts[i + 1]) / 2)
    for s in range(SEG):
        n = (s + 1) % SEG
        mb.face((rings[i][s], rings[i][n], rings[i + 1][n], rings[i + 1][s]), col, smooth=True)
nose = bm.verts.new(Vector((x_of(1.0), 0, -0.004)))
tail = bm.verts.new(Vector((x_of(-0.02), 0, 0)))
for s in range(SEG):
    n = (s + 1) % SEG
    mb.face((rings[-1][s], rings[-1][n], nose), "orange", smooth=True)
    mb.face((rings[0][n], rings[0][s], tail), "black", smooth=True)

# dorsal fin
db, do = [], []
for k in range(6):
    t = 0.24 + k / 5 * 0.50
    base = Vector((x_of(t), 0, HALF_H * prof(t)[0] * 0.85))
    lift = 0.026 * (0.35 + 0.65 * math.sin(math.pi * k / 5) ** 0.8)
    db.append(base)
    do.append(base + Vector((-0.006, 0, lift)))
mb.fin(db, do)

# anal fin
ab, ao = [], []
for k in range(5):
    t = 0.18 + k / 4 * 0.20
    base = Vector((x_of(t), 0, -HALF_H * prof(t)[0] * 0.85))
    ab.append(base)
    ao.append(base + Vector((-0.010, 0, -0.022 * math.sin(math.pi * (0.15 + 0.7 * k / 4)))))
mb.fin(ab, ao)

# tail fin: rounded fan
tb, to = [], []
for k in range(6):
    a = math.radians(-50 + 100 * k / 5)
    tb.append(Vector((x_of(0.02), 0, math.sin(a) * HALF_H * 0.18)))
    to.append(Vector((x_of(0.02) - math.cos(a) * 0.055, 0, math.sin(a) * 0.050)))
mb.fin(tb, to)

# pectoral fins: flat rounded paddles on the body side, angled outwards
for side in (1, -1):
    t = 0.64
    h, w = prof(t)
    root = Vector((x_of(t), side * HALF_W * w * 0.92, -HALF_H * h * 0.15))
    pb, po = [], []
    for k in range(4):
        a = math.radians(-40 + 80 * k / 3)
        pb.append(root + Vector((0, 0, math.sin(a) * 0.007)))
        po.append(root + Vector((-0.024 * math.cos(a) - 0.004, side * 0.011, math.sin(a) * 0.016)))
    mb.fin(pb, po)

# eyes: big and friendly, with a shine dot
for side in (1, -1):
    t = 0.86
    h, w = prof(t)
    c = Vector((x_of(t), side * HALF_W * w * 0.80, HALF_H * h * 0.22))
    mb.sphere(c, 0.0105, "eye", segs=8, rings=5)
    mb.sphere(c + Vector((0.004, side * 0.0085, 0.004)), 0.0028, "shine", segs=5, rings=3)

# friendly smile from the mouth back towards the eye (no teeth)
pc.smile_line(mb, surface, 0.985, 0.925, -22, -6, width=0.0028)

mb.rotate_nose_to_plus_y()
fish = mb.to_object("Clownfish")

# nose at y = +0.10, tail fin tip at y = -0.155
pc.add_swim_rig(fish, joints_y=[0.105, 0.03, -0.02, -0.07, -0.16],
                amplitudes_deg=[2.5, 4.0, 7.0, 12.0], phase_step=0.7, seconds=1.0)

pc.add_eye_bones(fish, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = fish.dimensions
print(f"CREATURE|Clownfish|tris={pc.triangle_count(fish)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "Clownfish.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "Clownfish_preview.png"), size=0.25)
print("DONE|Clownfish")
