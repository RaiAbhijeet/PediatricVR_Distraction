# PediatricVR — Yellow tang (small school fish, budget <= 900 triangles).
# All yellow, tall disc-shaped body, small pointed snout, small white spine mark near the tail.
# Usage: blender -b --factory-startup -P yellow_tang.py -- <unity_out_dir> [<preview_dir>]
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
LENGTH, HALF_H, HALF_W, SEG = 0.17, 0.066, 0.018, 16
# (t, height factor, width factor); t = 0 tail end, t = 1 snout tip. Tall disc, then a small snout.
PROFILE = [(0.00, 0.12, 0.28), (0.08, 0.20, 0.34), (0.20, 0.55, 0.65), (0.34, 0.90, 0.92),
           (0.46, 1.00, 1.00), (0.58, 0.98, 1.00), (0.70, 0.85, 0.88), (0.80, 0.58, 0.64),
           (0.88, 0.34, 0.42), (0.94, 0.20, 0.28), (0.98, 0.13, 0.18)]
# Small white spine mark on both sides near the tail: (t_from, t_to, min elev, max elev)
SPINE = (0.12, 0.20, -11.25, 11.25)
TS_EXTRA = [0.12, 0.20]


def prof(t):
    for (t0, h0, w0), (t1, h1, w1) in zip(PROFILE, PROFILE[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return h0 + (h1 - h0) * k, w0 + (w1 - w0) * k
    return PROFILE[-1][1], PROFILE[-1][2]


def colour_at(t, ang):
    e = math.degrees(math.atan2(math.sin(ang), abs(math.cos(ang))))
    a, b, lo, hi = SPINE
    return "white" if a <= t <= b and lo <= e <= hi else "yellow"


def x_of(t):
    return -LENGTH / 2 + t * LENGTH


def surface(t, ang):
    h, w = prof(t)
    return Vector((x_of(t), math.cos(ang) * HALF_W * w, math.sin(ang) * HALF_H * h))


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm

ts = {round(i / 9 * 0.98, 4) for i in range(10)} | set(TS_EXTRA)
ts = sorted(t for t in ts if 0.0 <= t <= 0.98)
rings = [[bm.verts.new(surface(t, 2 * math.pi * s / SEG)) for s in range(SEG)] for t in ts]
for i in range(len(rings) - 1):
    tm = (ts[i] + ts[i + 1]) / 2
    for s in range(SEG):
        n = (s + 1) % SEG
        ang = 2 * math.pi * (s + 0.5) / SEG
        mb.face((rings[i][s], rings[i][n], rings[i + 1][n], rings[i + 1][s]), colour_at(tm, ang), smooth=True)
nose = bm.verts.new(Vector((x_of(1.03), 0, -0.002)))
tail = bm.verts.new(Vector((x_of(-0.02), 0, 0)))
for s in range(SEG):
    n = (s + 1) % SEG
    mb.face((rings[-1][s], rings[-1][n], nose), "yellow", smooth=True)
    mb.face((rings[0][n], rings[0][s], tail), "yellow", smooth=True)

# dorsal fin: tall and soft
db, do = [], []
for k in range(8):
    t = 0.20 + k / 7 * 0.58
    base = Vector((x_of(t), 0, HALF_H * prof(t)[0] * 0.90))
    lift = 0.028 * (0.45 + 0.55 * math.sin(math.pi * (0.1 + 0.8 * k / 7)))
    db.append(base)
    do.append(base + Vector((-0.007, 0, lift)))
mb.fin(db, do, colour="yellow", rim_colour="yellow")

# anal fin
ab, ao = [], []
for k in range(6):
    t = 0.20 + k / 5 * 0.40
    base = Vector((x_of(t), 0, -HALF_H * prof(t)[0] * 0.90))
    ab.append(base)
    ao.append(base + Vector((-0.008, 0, -0.022 * math.sin(math.pi * (0.1 + 0.8 * k / 5)))))
mb.fin(ab, ao, colour="yellow", rim_colour="yellow")

# tail fin: gentle crescent fan
tb, to = [], []
for k in range(7):
    a = math.radians(-58 + 116 * k / 6)
    tb.append(Vector((x_of(0.02), 0, math.sin(a) * HALF_H * 0.18)))
    to.append(Vector((x_of(0.02) - 0.046 + 0.016 * abs(math.sin(a)) ** 1.5, 0, math.sin(a) * 0.052)))
mb.fin(tb, to, colour="yellow", rim_colour="yellow")

# pectoral fins: small paddles
for side in (1, -1):
    t = 0.60
    h, w = prof(t)
    root = Vector((x_of(t), side * HALF_W * w * 0.92, -HALF_H * h * 0.12))
    pb, po = [], []
    for k in range(4):
        a = math.radians(-40 + 80 * k / 3)
        pb.append(root + Vector((0, 0, math.sin(a) * 0.007)))
        po.append(root + Vector((-0.024 * math.cos(a) - 0.004, side * 0.010, math.sin(a) * 0.015)))
    mb.fin(pb, po, colour="yellow", rim_colour="yellow")

# eyes: big and friendly, with a shine dot
for side in (1, -1):
    t = 0.80
    h, w = prof(t)
    c = Vector((x_of(t), side * HALF_W * w * 0.78, HALF_H * h * 0.28))
    mb.sphere(c, 0.0105, "eye", segs=8, rings=5)
    mb.sphere(c + Vector((0.004, side * 0.0085, 0.004)), 0.0028, "shine", segs=5, rings=3)

# friendly smile from the mouth back towards the eye (no teeth)
pc.smile_line(mb, surface, 1.01, 0.94, -18, -4, width=0.0028)

mb.rotate_nose_to_plus_y()
fish = mb.to_object("YellowTang")

pc.add_swim_rig(fish, joints_y=[0.09, 0.03, -0.02, -0.07, -0.155],
                amplitudes_deg=[3.0, 5.0, 9.0, 15.0], phase_step=0.7, seconds=1.0)

pc.add_eye_bones(fish, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = fish.dimensions
print(f"CREATURE|YellowTang|tris={pc.triangle_count(fish)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "YellowTang.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "YellowTang_preview.png"), size=0.25)
print("DONE|YellowTang")
