# PediatricVR — Manta ray (large animal, budget <= 3000 triangles, wingspan about 1.7 m).
# Usage: blender -b --factory-startup -P manta_ray.py -- <unity_out_dir> [<preview_dir>]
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

# Built with the nose on +X, wings along Y, Z up; turned to +Y (wings along X) at the end.
HALF_SPAN = 0.85
RINGS = [0.0, 0.12, 0.25, 0.38, 0.52, 0.66, 0.80, 0.90, 1.0]   # radial rows of the disc
EDGE_PTS = 9                                                    # outline points per wing edge
WING_JOINTS = [0.0, 0.30, 0.58, 0.88]                           # wing bone joints (distance from centre line)


def wy(s):
    """Lateral position along the wing; saturates near the tip so the tip is rounded."""
    return HALF_SPAN * (1 - (1 - s) ** 1.5)


def leading(s):
    return 0.40 - 0.66 * s ** 1.3


def trailing(s):
    return -0.42 + 0.16 * s ** 0.6


def make_outline():
    """Diamond with rounded wings, counter-clockwise seen from above: nose, +Y wing, tail root, -Y wing."""
    pts = [Vector((leading(0), 0, 0))]
    for sign in (1, -1):
        edge = [i / (EDGE_PTS + 1) for i in range(1, EDGE_PTS + 1)]
        tip = Vector(((leading(1) + trailing(1)) / 2, sign * HALF_SPAN, 0))
        if sign == 1:
            pts += [Vector((leading(s), sign * wy(s), 0)) for s in edge] + [tip]
            pts += [Vector((trailing(s), sign * wy(s), 0)) for s in reversed(edge)]
            pts.append(Vector((trailing(0), 0, 0)))
        else:
            pts += [Vector((trailing(s), sign * wy(s), 0)) for s in edge] + [tip]
            pts += [Vector((leading(s), sign * wy(s), 0)) for s in reversed(edge)]
    return pts


OUTLINE = make_outline()


def outline_r(x, y):
    """How far (0..1) a point is from the centre towards the outline."""
    ang = math.atan2(y, x)
    dx, dy = math.cos(ang), math.sin(ang)
    for k, a in enumerate(OUTLINE):
        d = OUTLINE[(k + 1) % len(OUTLINE)] - a
        det = -dx * d.y + d.x * dy
        if abs(det) < 1e-9:
            continue
        t = (-a.x * d.y + d.x * a.y) / det
        u = (dx * a.y - dy * a.x) / det
        if t > 0 and 0 <= u <= 1:
            return math.hypot(x, y) / t
    return 1.0


def bump(x, y):
    return math.exp(-(((x - 0.02) / 0.30) ** 2 + (y / 0.17) ** 2))


def z_top(x, y, r):
    return 0.004 + 0.008 * (1 - r ** 3) + 0.085 * bump(x, y) * (1 - r ** 4)


def z_bot(x, y, r):
    return -(0.004 + 0.004 * (1 - r ** 3) + 0.045 * bump(x, y) * (1 - r ** 4))


def outward_face(mb, verts, colour, hint, smooth=False):
    """Face whose normal points along `hint` (flips the winding if needed)."""
    n = (verts[1].co - verts[0].co).cross(verts[2].co - verts[0].co)
    f = mb.face(verts if n.dot(hint) >= 0 else tuple(reversed(verts)), colour)
    f.smooth = smooth
    return f


pc.reset_scene()
mb = pc.MeshBuilder()
bm = mb.bm
UP, DOWN = Vector((0, 0, 1)), Vector((0, 0, -1))

# disc: radial rows scaled from the centre towards the outline; top dark, underside light
n_out = len(OUTLINE)
top = [[bm.verts.new(Vector((0, 0, z_top(0, 0, 0))))]]
for r in RINGS[1:]:
    row = []
    for p in OUTLINE:
        x, y = p.x * r, p.y * r
        row.append(bm.verts.new(Vector((x, y, z_top(x, y, r)))))
    top.append(row)
bottom = [[bm.verts.new(Vector((0, 0, z_bot(0, 0, 0))))]]
for r in RINGS[1:]:
    bottom.append([bm.verts.new(Vector((p.x * r, p.y * r, z_bot(p.x * r, p.y * r, r)))) for p in OUTLINE])
for j in range(len(RINGS) - 1):
    for k in range(n_out):
        n = (k + 1) % n_out
        for rows, colour, hint in ((top, "manta_top", UP), (bottom, "belly", DOWN)):
            if j == 0:
                outward_face(mb, (rows[0][0], rows[1][k], rows[1][n]), colour, hint, smooth=True)
            else:
                outward_face(mb, (rows[j][k], rows[j][n], rows[j + 1][n], rows[j + 1][k]), colour, hint, smooth=True)
for k in range(n_out):                                  # thin rim band, so top and underside never touch
    n = (k + 1) % n_out
    outward_face(mb, (top[-1][k], top[-1][n], bottom[-1][n], bottom[-1][k]), "manta_top",
                 Vector((OUTLINE[k].x + OUTLINE[n].x, OUTLINE[k].y + OUTLINE[n].y, 0)))

# cephalic lobes: two small paddles at the front of the head, curling forward
for sign in (1, -1):
    lb, lo = [], []
    for k in range(5):
        s = 0.10 + 0.15 * k / 4
        base = Vector((leading(s) - 0.03, sign * wy(s), 0.004))
        reach = 0.05 + 0.17 * math.sin(math.pi * (0.15 + 0.7 * k / 4))
        lb.append(base)
        lo.append(base + Vector((reach, -sign * 0.015, 0.0)))
    mb.fin(lb, lo, rim=0.25, colour="manta_top", rim_colour="belly")

# smile: thin dark line on the underside of the head (ends curl towards the nose)
lo, hi = [], []
for k in range(9):
    y = -0.14 + 0.28 * k / 8
    x = 0.24 + 0.08 * (y / 0.14) ** 2
    for off, row in ((-0.005, lo), (0.005, hi)):
        r = outline_r(x + off, y)
        row.append(bm.verts.new(Vector((x + off, y, z_bot(x + off, y, r) - 0.003))))
for k in range(8):
    outward_face(mb, (lo[k], lo[k + 1], hi[k + 1], hi[k]), "manta_top", DOWN)

# eyes: small, at the sides of the head, with a shine dot
for sign in (1, -1):
    x, y = 0.22, sign * 0.17
    c = Vector((x, y, z_top(x, y, outline_r(x, y)) + 0.012))
    mb.sphere(c, 0.032, "eye", segs=8, rings=5)
    mb.sphere(c + Vector((0.012, sign * 0.012, 0.022)), 0.009, "shine", segs=6, rings=4)

# thin tail
tail_sections = [(-1.30, 0.006, 0.006, 0), (-1.15, 0.008, 0.008, 0), (-0.95, 0.012, 0.012, 0),
                 (-0.75, 0.018, 0.018, 0), (-0.55, 0.026, 0.026, 0), (-0.42, 0.034, 0.030, 0),
                 (-0.30, 0.040, 0.035, 0)]
mb.loft(tail_sections, 8, lambda i, s: "belly" if s >= 4 else "manta_top", cap_back="manta_top")

mb.rotate_nose_to_plus_y()
ray = mb.to_object("MantaRay")

# spine: tiny up-and-down wave along the body, nose at y = +0.40, tail tip at y = -1.30
SECONDS = 3.0
arm = pc.add_swim_rig(ray, joints_y=[0.45, 0.15, -0.15, -0.50, -0.90, -1.30],
                      amplitudes_deg=[0.5, 1.0, 1.5, 3.0, 5.0], phase_step=0.7, seconds=SECONDS, axis="X")

# wing bones: three per side along X, parented to Spine1, in the same armature
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for tag, sign in (("R", 1), ("L", -1)):
    parent = eb["Spine1"]
    for i in range(3):
        b = eb.new(f"Wing{tag}{i}")
        b.head = Vector((sign * WING_JOINTS[i], 0, 0))
        b.tail = Vector((sign * WING_JOINTS[i + 1], 0, 0))
        b.roll = 0.0
        b.parent = parent
        b.use_connect = i > 0
        parent = b
bpy.ops.object.mode_set(mode="OBJECT")

# wing weights: wing influence grows with distance from the centre line; inside the wing the three
# bones blend linearly between their centres; the rest of the weight stays on the spine bones
centres = [(a + b) / 2 for a, b in zip(WING_JOINTS, WING_JOINTS[1:])]
for tag in "RL":
    for i in range(3):
        ray.vertex_groups.new(name=f"Wing{tag}{i}")
for v in ray.data.vertices:
    d = abs(v.co.x)
    k = min(max((d - 0.03) / (0.22 - 0.03), 0.0), 1.0)
    f = k * k * (3 - 2 * k)
    if f <= 0:
        continue
    tag = "R" if v.co.x > 0 else "L"
    for g in [(ray.vertex_groups[g.group], g.weight) for g in v.groups]:
        g[0].add([v.index], g[1] * (1 - f), "REPLACE")
    if d <= centres[0]:
        w = [1.0, 0.0, 0.0]
    elif d >= centres[-1]:
        w = [0.0, 0.0, 1.0]
    else:
        w = [0.0, 0.0, 0.0]
        for i in range(2):
            if centres[i] <= d <= centres[i + 1]:
                t = (d - centres[i]) / (centres[i + 1] - centres[i])
                w[i], w[i + 1] = 1 - t, t
                break
    for i in range(3):
        if w[i] > 0:
            ray.vertex_groups[f"Wing{tag}{i}"].add([v.index], f * w[i], "REPLACE")

# slow, graceful flap: wave travels from the wing root to the tip, same "Swim" action as the spine
frames = int(round(SECONDS * 24))
WING_AMP, WING_PHASE = [6.0, 11.0, 16.0], 0.8
for tag in "RL":
    for i in range(3):
        pb = arm.pose.bones[f"Wing{tag}{i}"]
        pb.rotation_mode = "XYZ"
        for fr in range(0, frames + 1, 2):
            ang = math.radians(WING_AMP[i]) * math.sin(2 * math.pi * fr / frames - WING_PHASE * i)
            pb.rotation_euler = (ang, 0.0, 0.0)
            pb.keyframe_insert("rotation_euler", frame=fr)

pc.add_eye_bones(ray, mb.eye_indices)       # EyeL/EyeR: blink and wink in Unity (Greeter)

dims = ray.dimensions
print(f"CREATURE|MantaRay|tris={pc.triangle_count(ray)}|size_m=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

os.makedirs(OUT, exist_ok=True)
pc.save_palette(OUT)
pc.export_fbx(os.path.join(OUT, "MantaRay.fbx"))
if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    pc.render_previews(os.path.join(PREVIEW, "MantaRay_preview.png"), size=1.8,
                       frames=(0, 6, 12, 18))
print("DONE|MantaRay")
