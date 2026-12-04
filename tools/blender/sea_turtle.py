# PediatricVR - Sea turtle, the "guided creature" (large animal, budget <= 3000 triangles).
# Usage: blender -b --factory-startup -P sea_turtle.py -- <unity_out_dir> [<preview_dir>]
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import pvr_common as pc  # noqa: E402
from mathutils import Vector  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
PREVIEW = args[1] if len(args) > 1 else None

# Built along +X (nose), Z up, +Y = turtle's left; turned to +Y at the end.
HALF_L, HALF_W, HEIGHT, BELLY = 0.33, 0.245, 0.20, 0.045
SKIN = "turtle_skin"
# ring vertex angles in degrees (0 = +Y side, 90 = top); extra angles sit exactly on every colour border
ANGLES = [0, 16, 40, 64, 70, 90, 110, 116, 140, 164, 180, 210, 240, 270, 300, 330]
SEG = len(ANGLES)
BAND = ["rim", "costal", "costal", "seam", "vert", "vert", "seam", "costal", "costal", "rim"] + ["belly"] * 6
# seams across the shell (u = -1 tail .. +1 head); rings are added exactly at both edges of every seam
SEAM_W = 0.035
SEAMS_VERT = [-0.55, -0.20, 0.15, 0.50]
SEAMS_COSTAL = [-0.40, 0.00, 0.40]


def in_seams(u, seams):
    return any(abs(u - c) < SEAM_W for c in seams)


def shell_col(u, k):
    """Colour of the quad at shell position u (middle of the ring gap) and ring segment k."""
    band = BAND[k]
    if band in ("rim", "seam"):
        return "shell_dark"
    if band == "belly":
        return "belly"
    seams = SEAMS_VERT if band == "vert" else SEAMS_COSTAL
    return "shell_dark" if in_seams(u, seams) else "shell_green"


def make_us():
    edges = sorted(c + d * SEAM_W for c in SEAMS_VERT + SEAMS_COSTAL for d in (-1, 1))
    base = [-0.97 + i * (1.93 / 19) for i in range(20)]
    base = [u for u in base if all(abs(u - e) > 0.03 for e in edges)
            and not in_seams(u, SEAMS_VERT + SEAMS_COSTAL)]
    return sorted(base + edges)


US = make_us()


def shell_ring(u):
    p = math.sqrt(max(0.0, 1 - u * u))
    hw, ht, hb = HALF_W * p * (1 - 0.12 * u), HEIGHT * p ** 0.9, BELLY * p
    ring = []
    for deg in ANGLES:
        a = math.radians(deg)
        s = math.sin(a)
        ring.append(Vector((u * HALF_L, math.cos(a) * hw, s * (ht if s > 0 else hb))))
    return ring


def paddle(mb, root, direction, length, half_w, half_t, seg=8):
    """Flattened tapered paddle (flipper) as a loft, placed at `root` pointing along `direction`.
    Returns the new BMVerts (for skin weights; bmesh reuses freed slots, so index ranges are not safe)."""
    before = set(mb.bm.verts)
    ex = Vector(direction).normalized()
    ey = Vector((0, 0, 1)).cross(ex).normalized()
    ez = ex.cross(ey)
    prof = [(0.00, 0.50, 1.00), (0.18, 0.72, 0.95), (0.40, 0.90, 0.80), (0.62, 0.80, 0.60),
            (0.82, 0.58, 0.45), (0.96, 0.38, 0.34)]
    secs = [(t * length, w * half_w, h * half_t, 0.0) for t, w, h in prof]
    mb.loft(secs, seg, lambda i, s: SKIN, cap_front=SKIN, cap_back=SKIN)
    new = [v for v in mb.bm.verts if v not in before]
    for v in new:
        x, y, z = v.co
        v.co = root + ex * x + ey * y + ez * z
    return new


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm

# shell: domed top, flat belly, dark rim; fans close both ends
rings = [[bm.verts.new(v) for v in shell_ring(u)] for u in US]
for i in range(len(rings) - 1):
    for k in range(SEG):
        n = (k + 1) % SEG
        mb.face((rings[i][k], rings[i][n], rings[i + 1][n], rings[i + 1][k]), shell_col((US[i] + US[i + 1]) / 2, k), smooth=True)
front, back = bm.verts.new(Vector((HALF_L * 1.0, 0, 0.0))), bm.verts.new(Vector((-HALF_L * 1.0, 0, 0.0)))
for k in range(SEG):
    n = (k + 1) % SEG
    mb.face((rings[-1][k], rings[-1][n], front), shell_col(US[-1], k), smooth=True)
    mb.face((rings[0][n], rings[0][k], back), shell_col(US[0], k), smooth=True)

# head: rounded, tucked under the shell front
HEAD = [(0.27, 0.055, 0.050, -0.005), (0.33, 0.076, 0.066, 0.000), (0.390, 0.088, 0.076, 0.008),
        (0.445, 0.072, 0.062, 0.004), (0.485, 0.040, 0.034, -0.002)]
mb.loft(HEAD, 10, lambda i, s: SKIN, cap_front=SKIN, cap_back=SKIN)


def head_surface(x, ang):
    """Point on the head loft (linear between sections): x along the body, ang as in the loft rings."""
    for (x0, w0, h0, z0), (x1, w1, h1, z1) in zip(HEAD, HEAD[1:]):
        if x0 <= x <= x1:
            k = (x - x0) / (x1 - x0)
            w, h, z = w0 + (w1 - w0) * k, h0 + (h1 - h0) * k, z0 + (z1 - z0) * k
            return Vector((x, math.cos(ang) * w, z + math.sin(ang) * h))
    raise ValueError(x)


# friendly smile from the front of the head back to below the eye (no beak edge, no teeth)
pc.smile_line(mb, head_surface, 0.478, 0.405, -30, -8, width=0.005, lift=0.0015)

# short rounded tail
mb.loft([(-0.385, 0.018, 0.016, -0.012), (-0.36, 0.028, 0.024, -0.010), (-0.30, 0.045, 0.036, -0.004)],
        8, lambda i, s: SKIN, cap_back=SKIN)

# eyes: big and friendly, with a shine dot
for side in (1, -1):
    c = Vector((0.418, side * 0.068, 0.034))
    mb.sphere(c, 0.029, "eye", segs=8, rings=5)
    mb.sphere(c + Vector((0.013, side * 0.017, 0.014)), 0.0075, "shine", segs=5, rings=3)

# flippers: name -> (root, direction, length, half width, half thickness)
FLIPPERS = {}
for side, tag in ((-1, "R"), (1, "L")):      # old +Y (left) becomes -X after the turn; named by the final axes
    FLIPPERS["FlipperFront" + tag] = (Vector((0.16, side * 0.155, -0.020)), Vector((-0.42, side * 0.90, -0.18)),
                                      0.34, 0.075, 0.016)
    FLIPPERS["FlipperBack" + tag] = (Vector((-0.20, side * 0.120, -0.015)), Vector((-0.65, side * 0.72, -0.10)),
                                     0.17, 0.060, 0.015)
ranges = {n: paddle(mb, *spec) for n, spec in FLIPPERS.items()}

mb.rotate_nose_to_plus_y()
bm.verts.index_update()
ranges = {n: [v.index for v in vs] for n, vs in ranges.items()}      # mesh indices = bm order in to_mesh
turtle = mb.to_object("SeaTurtle")

# ── rig: gentle head bob on the spine, slow flying stroke on the flippers ──
SECONDS, FPS = 2.0, 24
arm = pc.add_swim_rig(turtle, joints_y=[0.44, 0.20, -0.04, -0.24, -0.42],
                      amplitudes_deg=[3.0, 1.5, 1.0, 2.0], phase_step=0.5, seconds=SECONDS, fps=FPS, axis="X")
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for name, (root, d, length, _w, _t) in FLIPPERS.items():
    new_root = Vector((-root.y, root.x, root.z))                   # same turn as rotate_nose_to_plus_y
    new_dir = Vector((-d.y, d.x, d.z)).normalized()
    b = arm.data.edit_bones.new(name)
    b.head, b.tail = new_root, new_root + new_dir * length * 0.7
    b.align_roll(Vector((0, 1, 0)))        # local Z = forward: Z rotation flaps, X rotation sweeps
    b.parent = arm.data.edit_bones["Spine1"]
bpy.ops.object.mode_set(mode="OBJECT")

spine_groups = [g for g in turtle.vertex_groups if g.name.startswith("Spine")]
for name, idx in ranges.items():
    grp = turtle.vertex_groups.new(name=name)
    for g in spine_groups:
        g.remove(idx)
    grp.add(idx, 1.0, "REPLACE")

frames = int(round(SECONDS * FPS))
STROKE = {"FlipperFront": (30.0, 12.0, 0.0), "FlipperBack": (9.0, 10.0, 1.6)}   # flap deg, sweep deg, phase lag
for name in FLIPPERS:
    flap, sweep, lag = STROKE[name[:-1]]
    sign = 1.0 if name.endswith("R") else -1.0          # R bone points to +X: negative Z rotation lifts it
    pb = arm.pose.bones[name]
    pb.rotation_mode = "XYZ"
    for f in range(0, frames + 1, 2):
        ph = 2 * math.pi * f / frames - lag
        pb.rotation_euler = (math.radians(sweep) * math.cos(ph), 0.0,
                             -sign * math.radians(flap) * math.sin(ph))
        pb.keyframe_insert("rotation_euler", frame=f)

pc.add_eye_bones(turtle, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = turtle.dimensions
print(f"CREATURE|SeaTurtle|tris={pc.triangle_count(turtle)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "SeaTurtle.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "SeaTurtle_preview.png"), size=0.8)
print("DONE|SeaTurtle")
