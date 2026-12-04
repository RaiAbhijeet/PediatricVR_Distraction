# PediatricVR — Blue tang (small school fish, budget <= 900 triangles).
# Blue body, navy "palette" sweep mark on the side, yellow tail and pectoral fins.
# Usage: blender -b --factory-startup -P blue_tang.py -- <unity_out_dir> [<preview_dir>]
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
LENGTH, HALF_H, HALF_W = 0.17, 0.056, 0.020
# (t, height factor, width factor); t = 0 tail end, t = 1 nose
PROFILE = [(0.00, 0.14, 0.30), (0.08, 0.22, 0.36), (0.20, 0.52, 0.62), (0.35, 0.86, 0.90),
           (0.50, 1.00, 1.00), (0.62, 0.98, 1.00), (0.74, 0.86, 0.90), (0.84, 0.64, 0.70),
           (0.92, 0.42, 0.50), (0.97, 0.22, 0.30)]
# Navy sweep mark: a lens on both sides, from behind the eye (t=0.82) towards the tail (t=0.20).
MARK_T0, MARK_T1 = 0.20, 0.82


def mark_edges(t):
    """Elevation (deg) of the mark's lower and upper edge at body position t (blunt ends, never zero width)."""
    tc = min(max(t, MARK_T0), MARK_T1)
    k = max(0.12, math.sin(math.pi * (tc - MARK_T0) / (MARK_T1 - MARK_T0)) ** 0.7)
    return 12 - 50 * k, 12 + 62 * k


def prof(t):
    for (t0, h0, w0), (t1, h1, w1) in zip(PROFILE, PROFILE[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return h0 + (h1 - h0) * k, w0 + (w1 - w0) * k
    return PROFILE[-1][1], PROFILE[-1][2]


def ring_angles(t):
    """Ring vertex angles (deg): bottom pole, 7 on the right, top pole, 7 on the left. The mark's lower,
    middle and upper edge loops (indices 3-5 right, 11-13 left) are real vertices, so its outline is smooth."""
    lo, hi = mark_edges(t)
    mid = (lo + hi) / 2
    right = [-90 + (lo + 90) / 3, -90 + 2 * (lo + 90) / 3, lo, mid, hi, hi + (90 - hi) / 3, hi + 2 * (90 - hi) / 3]
    return [-90.0] + right + [90.0] + [180 - e for e in reversed(right)]


MARK_QUADS = {3, 4, 11, 12}   # quads between lo-mid and mid-hi loops on each side


def x_of(t):
    return -LENGTH / 2 + t * LENGTH


def surface(t, ang):
    h, w = prof(t)
    return Vector((x_of(t), math.cos(ang) * HALF_W * w, math.sin(ang) * HALF_H * h))


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm

MARK_RINGS = [round(MARK_T0 + (MARK_T1 - MARK_T0) * i / 8, 4) for i in range(9)]
ts = sorted([0.0, 0.10] + MARK_RINGS + [0.91, 0.97])
rings = [[bm.verts.new(surface(t, math.radians(a))) for a in ring_angles(t)] for t in ts]
NS = len(rings[0])
for i in range(len(rings) - 1):
    in_mark = MARK_T0 - 1e-6 <= ts[i] and ts[i + 1] <= MARK_T1 + 1e-6
    for s in range(NS):
        n = (s + 1) % NS
        navy = in_mark and s in MARK_QUADS
        mb.face((rings[i][s], rings[i][n], rings[i + 1][n], rings[i + 1][s]), "navy" if navy else "blue", smooth=True)
nose = bm.verts.new(Vector((x_of(1.0), 0, -0.004)))
tail = bm.verts.new(Vector((x_of(-0.02), 0, 0)))
for s in range(NS):
    n = (s + 1) % NS
    mb.face((rings[-1][s], rings[-1][n], nose), "blue", smooth=True)
    mb.face((rings[0][n], rings[0][s], tail), "blue", smooth=True)

# dorsal fin: long, soft, blue with a navy rim
db, do = [], []
for k in range(8):
    t = 0.20 + k / 7 * 0.62
    base = Vector((x_of(t), 0, HALF_H * prof(t)[0] * 0.88))
    lift = 0.026 * (0.45 + 0.55 * math.sin(math.pi * (0.1 + 0.8 * k / 7)))
    db.append(base)
    do.append(base + Vector((-0.007, 0, lift)))
mb.fin(db, do, colour="blue", rim_colour="navy")

# anal fin
ab, ao = [], []
for k in range(6):
    t = 0.18 + k / 5 * 0.42
    base = Vector((x_of(t), 0, -HALF_H * prof(t)[0] * 0.88))
    ab.append(base)
    ao.append(base + Vector((-0.008, 0, -0.020 * math.sin(math.pi * (0.1 + 0.8 * k / 5)))))
mb.fin(ab, ao, colour="blue", rim_colour="navy")

# tail fin: yellow, slightly forked (crescent) fan
tb, to = [], []
for k in range(7):
    a = math.radians(-58 + 116 * k / 6)
    tb.append(Vector((x_of(0.02), 0, math.sin(a) * HALF_H * 0.20)))
    to.append(Vector((x_of(0.02) - 0.046 + 0.016 * abs(math.sin(a)) ** 1.5, 0, math.sin(a) * 0.052)))
mb.fin(tb, to, colour="yellow", rim_colour="yellow")

# pectoral fins: small yellow paddles
for side in (1, -1):
    t = 0.62
    h, w = prof(t)
    root = Vector((x_of(t), side * HALF_W * w * 0.92, -HALF_H * h * 0.12))
    pb, po = [], []
    for k in range(4):
        a = math.radians(-40 + 80 * k / 3)
        pb.append(root + Vector((0, 0, math.sin(a) * 0.007)))
        po.append(root + Vector((-0.024 * math.cos(a) - 0.004, side * 0.010, math.sin(a) * 0.015)))
    mb.fin(pb, po, colour="blue", rim_colour="yellow")

# eyes: big and friendly, with a shine dot (placed on the blue head, ahead of the mark)
for side in (1, -1):
    t = 0.88
    h, w = prof(t)
    c = Vector((x_of(t), side * HALF_W * w * 0.80, HALF_H * h * 0.30))
    mb.sphere(c, 0.0105, "eye", segs=8, rings=5)
    mb.sphere(c + Vector((0.004, side * 0.0085, 0.004)), 0.0028, "shine", segs=5, rings=3)

# friendly smile from the mouth back towards the eye (no teeth)
pc.smile_line(mb, surface, 0.985, 0.925, -22, -6, width=0.0028)

mb.rotate_nose_to_plus_y()
fish = mb.to_object("BlueTang")

# nose at y = +0.085, tail fin tip at y = -0.15
pc.add_swim_rig(fish, joints_y=[0.09, 0.03, -0.02, -0.07, -0.155],
                amplitudes_deg=[3.0, 5.0, 9.0, 15.0], phase_step=0.7, seconds=1.0)

pc.add_eye_bones(fish, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = fish.dimensions
print(f"CREATURE|BlueTang|tris={pc.triangle_count(fish)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "BlueTang.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "BlueTang_preview.png"), size=0.25)
print("DONE|BlueTang")
