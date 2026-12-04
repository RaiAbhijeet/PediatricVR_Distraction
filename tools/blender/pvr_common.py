# PediatricVR — shared helpers for generated creatures (Blender 5.x, run headless).
#
# Conventions (checked by the Unity EditMode tests in Assets/Tests/Editor):
#   - Units are metres. Creatures are built with the nose towards Blender +Y, Z up.
#     The FBX export (forward -Z, up Y) plus Unity's baked axis conversion then makes
#     them face Unity +Z (checked by the FacesPositiveZ test).
#   - Colours come from one shared palette texture. Every face samples exactly one swatch,
#     so colour borders stay sharp at any distance. One shared material for all creatures.
#   - Swim animation: a bone chain along the body with a looping side-to-side wave,
#     action name "Swim", exported in the FBX.
import math
import os

import bmesh
import bpy
from mathutils import Vector

# ── Palette (order matters: it defines the swatch positions in the texture) ──
PALETTE = {
    "orange": (1.00, 0.42, 0.04),
    "white":  (0.97, 0.97, 0.95),
    "black":  (0.03, 0.03, 0.04),
    "eye":    (0.02, 0.02, 0.03),
    "shine":  (1.00, 1.00, 1.00),
    # fish
    "blue":         (0.08, 0.35, 0.85),
    "navy":         (0.03, 0.08, 0.25),
    "yellow":       (1.00, 0.82, 0.10),
    "belly":        (0.90, 0.92, 0.88),
    "grey":         (0.55, 0.62, 0.68),
    "grey_dark":    (0.30, 0.36, 0.42),
    "manta_top":    (0.18, 0.22, 0.32),
    # turtle
    "shell_green":  (0.35, 0.42, 0.18),
    "shell_dark":   (0.22, 0.28, 0.12),
    "turtle_skin":  (0.55, 0.62, 0.35),
    # environment
    "coral_pink":   (1.00, 0.45, 0.55),
    "coral_purple": (0.62, 0.35, 0.85),
    "seaweed":      (0.15, 0.55, 0.25),
    "seaweed_light": (0.35, 0.72, 0.30),
    "sand":         (0.86, 0.78, 0.58),
    "rock":         (0.42, 0.44, 0.48),
    "rock_dark":    (0.30, 0.32, 0.36),
    "star_orange":  (1.00, 0.55, 0.25),
    "star_red":     (0.90, 0.30, 0.25),
    "shell_cream":  (0.98, 0.90, 0.78),
    "shell_pink":   (0.95, 0.70, 0.65),
}
# Add new colours at the END only, and regenerate every creature afterwards
# (swatch UVs depend on the palette length): tools/blender/build_creatures.ps1
PALETTE_NAMES = list(PALETTE)
SWATCH_PX = 4                     # pixels per swatch (point-filtered in Unity)
MATERIAL_NAME = "PediatricVR_Creatures"
PALETTE_FILE = "PediatricVR_Palette.png"


def reset_scene():
    """Empty scene. The factory scene has a 2 m cube around the origin."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def swatch_uv(name):
    i = PALETTE_NAMES.index(name)
    return Vector(((i + 0.5) / len(PALETTE_NAMES), 0.5))


class MeshBuilder:
    """Collects geometry in one BMesh; every face is painted with one palette swatch."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self._eye_verts = []          # (BMVert, is_shine) of every "eye"/"shine" sphere
        self.eye_indices = []         # (vertex index, is_shine), filled by to_object for add_eye_bones

    def paint(self, face, colour):
        for loop in face.loops:
            loop[self.uv].uv = swatch_uv(colour)

    def face(self, verts, colour, smooth=False):
        f = self.bm.faces.new(verts)
        self.paint(f, colour)
        f.smooth = smooth
        return f

    def fin(self, base_pts, outer_pts, rim=0.16, colour="orange", rim_colour="black"):
        """Flat fin from a base line to an outer line; the outer `rim` part gets the rim colour.
        Double-sided by a mirrored copy on separate vertices (works with back-face culling)."""
        rows = (0.0, 1.0 - rim, 1.0)
        for side in (0, 1):
            grid = [[self.bm.verts.new(b.lerp(o, r)) for b, o in zip(base_pts, outer_pts)] for r in rows]
            for r in range(len(rows) - 1):
                col = colour if r == 0 else rim_colour
                for k in range(len(base_pts) - 1):
                    quad = (grid[r][k], grid[r][k + 1], grid[r + 1][k + 1], grid[r + 1][k])
                    self.face(quad if side == 0 else tuple(reversed(quad)), col)

    def sphere(self, center, radius, colour, segs=8, rings=5):
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius)
        for v in ret["verts"]:
            v.co += center
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            self.paint(f, colour)
            f.smooth = True
        if colour in ("eye", "shine"):
            self._eye_verts.extend((v, colour == "shine") for v in ret["verts"])

    def loft(self, sections, seg, colour_fn, cap_front=None, cap_back=None, smooth=True):
        """Rings of `seg` vertices along X; returns the rings.

        sections: list of (x, half_width, half_height, z_offset), back to front (increasing x).
        colour_fn(i, s): palette name for the quad between section i and i+1 at segment s
                         (s = 0 is the right side, counting up over the top).
        cap_front / cap_back: palette name to close that end with a fan (None = open).
        """
        rings = []
        for x, hw, hh, z in sections:
            rings.append([self.bm.verts.new(Vector((x, math.cos(2 * math.pi * k / seg) * hw,
                                                    z + math.sin(2 * math.pi * k / seg) * hh)))
                          for k in range(seg)])
        for i in range(len(rings) - 1):
            for k in range(seg):
                n = (k + 1) % seg
                self.face((rings[i][k], rings[i][n], rings[i + 1][n], rings[i + 1][k]),
                          colour_fn(i, k), smooth=smooth)
        if cap_front:
            x, _, _, z = sections[-1]
            tip = self.bm.verts.new(Vector((x + 1e-4, 0, z)))
            for k in range(seg):
                self.face((rings[-1][k], rings[-1][(k + 1) % seg], tip), cap_front, smooth=smooth)
        if cap_back:
            x, _, _, z = sections[0]
            tip = self.bm.verts.new(Vector((x - 1e-4, 0, z)))
            for k in range(seg):
                self.face((rings[0][(k + 1) % seg], rings[0][k], tip), cap_back, smooth=smooth)
        return rings

    def rotate_nose_to_plus_y(self):
        """Geometry is easiest to write with the nose on +X; turn it to Blender +Y."""
        for v in self.bm.verts:
            x, y, z = v.co
            v.co = Vector((-y, x, z))

    def to_object(self, name):
        mesh = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.verts.index_update()
        self.eye_indices = [(v.index, shine) for v, shine in self._eye_verts]
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(creature_material())
        return obj


def palette_image():
    img = bpy.data.images.get(PALETTE_FILE)
    if img:
        return img
    w, h = len(PALETTE_NAMES) * SWATCH_PX, SWATCH_PX
    img = bpy.data.images.new(PALETTE_FILE, width=w, height=h)
    px = []
    for _ in range(h):
        for x in range(w):
            r, g, b = PALETTE[PALETTE_NAMES[x // SWATCH_PX]]
            px += [r, g, b, 1.0]
    img.pixels = px
    return img


def save_palette(out_dir):
    img = palette_image()
    img.filepath_raw = os.path.join(out_dir, PALETTE_FILE)
    img.file_format = "PNG"
    img.save()


def creature_material():
    mat = bpy.data.materials.get(MATERIAL_NAME)
    if mat:
        return mat
    mat = bpy.data.materials.new(MATERIAL_NAME)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = palette_image()
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat


def triangle_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


# ── Swim rig ─────────────────────────────────────────────────────────────

def add_swim_rig(obj, joints_y, amplitudes_deg, phase_step=0.7, seconds=1.0, fps=24, name="Swim", axis="Z"):
    """Bone chain along the body (Y axis) with a looping side-to-side wave.

    joints_y: y positions of the bone heads/tails, nose first (len = bones + 1); works in
              either direction along Y.
    amplitudes_deg: amplitude per bone; small at the head, large at the tail.
    axis: "Z" = side-to-side (fish), "X" = up-and-down (dolphin, whale).
    Bones are named Spine0 (head) .. SpineN (tail); the Unity facing test relies on that.
    Returns the armature; extra bones (flippers, wings) can be added by the creature script.
    """
    arm_data = bpy.data.armatures.new(obj.name + "_Rig")
    arm = bpy.data.objects.new(obj.name + "_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    names, parent = [], None
    for i in range(len(joints_y) - 1):
        b = arm_data.edit_bones.new(f"Spine{i}")
        b.head = Vector((0, joints_y[i], 0))
        b.tail = Vector((0, joints_y[i + 1], 0))
        b.roll = 0.0
        if parent:
            b.parent = parent
            b.use_connect = True
        parent = b
        names.append(b.name)
    bpy.ops.object.mode_set(mode="OBJECT")

    # weights: linear blend between neighbouring bone centres, measured from the nose
    sign = 1.0 if joints_y[-1] > joints_y[0] else -1.0
    centres = [sign * (joints_y[i] + joints_y[i + 1]) / 2 for i in range(len(names))]
    groups = [obj.vertex_groups.new(name=n) for n in names]
    for v in obj.data.vertices:
        y = sign * v.co.y
        if y <= centres[0]:
            groups[0].add([v.index], 1.0, "REPLACE")
            continue
        if y >= centres[-1]:
            groups[-1].add([v.index], 1.0, "REPLACE")
            continue
        for i in range(len(centres) - 1):
            if centres[i] <= y <= centres[i + 1]:
                k = (y - centres[i]) / (centres[i + 1] - centres[i])
                groups[i].add([v.index], 1.0 - k, "REPLACE")
                groups[i + 1].add([v.index], k, "REPLACE")
                break

    obj.parent = arm
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm

    # looping wave: bone i yaws with amplitude A_i and a phase lag towards the tail
    scene = bpy.context.scene
    scene.render.fps = fps
    frames = int(round(seconds * fps))
    scene.frame_start, scene.frame_end = 0, frames
    arm.animation_data_create()
    action = bpy.data.actions.new(name)
    arm.animation_data.action = action
    for i, n in enumerate(names):
        pb = arm.pose.bones[n]
        pb.rotation_mode = "XYZ"
        for f in range(0, frames + 1, 2):
            ang = math.radians(amplitudes_deg[i]) * math.sin(2 * math.pi * f / frames - phase_step * i)
            pb.rotation_euler = (ang, 0.0, 0.0) if axis == "X" else (0.0, 0.0, ang)
            pb.keyframe_insert("rotation_euler", frame=f)
    return arm


# ── Export ───────────────────────────────────────────────────────────────

def smile_line(mb, surface, u_from, u_to, a_from_deg, a_to_deg, width, lift=0.0015,
               colour="black", steps=8, curve=2.2):
    """Friendly smile: a thin dark strip on both sides of a body built as rings around the X axis.

    surface(u, ang) -> Vector: point on the body at position u along it and ring angle ang (radians;
    0 = side line on the +Y side, +90 degrees = top), like the creature scripts' surface()/loft rings.
    The line runs from u_from (mouth, near the nose) to u_to and from a_from_deg to a_to_deg; with
    curve > 1 it stays low first and rises at the end, so the corner of the mouth turns up.
    width and lift (distance above the skin) are in metres. Mirrored to the -Y side automatically.
    """
    def side_ang(a_deg, side):
        return math.radians(a_deg) if side > 0 else math.pi - math.radians(a_deg)

    for side in (1, -1):
        lo, hi, out = [], [], []
        for k in range(steps + 1):
            s = k / steps
            u = u_from + (u_to - u_from) * s
            a = a_from_deg + (a_to_deg - a_from_deg) * s ** curve
            centre = (surface(u, 0.0) + surface(u, math.pi)) / 2
            r = max((surface(u, side_ang(a, side)) - centre).length, 1e-3)
            da = math.degrees(width / r) / 2
            p_lo, p_hi = surface(u, side_ang(a - da, side)), surface(u, side_ang(a + da, side))
            n_lo, n_hi = (p_lo - centre).normalized(), (p_hi - centre).normalized()
            lo.append(mb.bm.verts.new(p_lo + n_lo * lift))
            hi.append(mb.bm.verts.new(p_hi + n_hi * lift))
            out.append(n_lo)
        for k in range(steps):
            quad = (lo[k], lo[k + 1], hi[k + 1], hi[k])
            n = (quad[1].co - quad[0].co).cross(quad[2].co - quad[0].co)
            mb.face(quad if n.dot(out[k]) >= 0 else tuple(reversed(quad)), colour)


def add_eye_bones(obj, eye_indices, parent_bone="Spine0"):
    """Two bones, EyeR (+X side) and EyeL (-X side), each owning one eye with its shine dot.

    Call after add_swim_rig (and after any extra bones), with MeshBuilder.eye_indices. The bones point up
    (+Z) from the eye centre and are children of `parent_bone`, so the eyes follow the swim. Unity squashes
    them for a blink or wink (Greeter.cs). Eye vertices are moved out of every other vertex group.
    """
    arm = obj.parent
    if arm is None or arm.type != "ARMATURE":
        raise ValueError("add_eye_bones needs the armature from add_swim_rig as the object's parent")
    verts = obj.data.vertices
    eyes = {"EyeR": [i for i, sh in eye_indices if not sh and verts[i].co.x > 0],
            "EyeL": [i for i, sh in eye_indices if not sh and verts[i].co.x < 0]}
    if not eyes["EyeR"] or not eyes["EyeL"]:
        raise ValueError("expected one eye on each side (x > 0 and x < 0)")
    centres = {n: sum((verts[i].co for i in ids), Vector()) / len(ids) for n, ids in eyes.items()}
    radius = {n: max((verts[i].co - centres[n]).length for i in ids) for n, ids in eyes.items()}
    for i, sh in eye_indices:                       # shine dots belong to the nearer eye
        if sh:
            n = min(centres, key=lambda k: (verts[i].co - centres[k]).length)
            eyes[n].append(i)

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n in eyes:
        b = arm.data.edit_bones.new(n)
        b.head = centres[n]
        b.tail = centres[n] + Vector((0, 0, max(radius[n] * 1.5, 0.005)))
        b.parent = arm.data.edit_bones[parent_bone]
        b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")

    for n, ids in eyes.items():
        for vg in obj.vertex_groups:
            vg.remove(ids)
        obj.vertex_groups.new(name=n).add(ids, 1.0, "REPLACE")


def export_fbx(path):
    # Static pieces have no armature: export no animation, otherwise Blender writes a
    # take over the default scene range (10 s) and Unity would treat it as a swim clip.
    rigged = any(o.type == "ARMATURE" for o in bpy.context.scene.objects)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=False,
        object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        add_leaf_bones=False,
        use_armature_deform_only=True,
        bake_anim=rigged,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        bake_anim_simplify_factor=0.0,
        path_mode="STRIP",
    )


# ── Preview renders (for review before Unity) ───────────────────────────

def _background(a):
    import numpy as np
    hgt = a.shape[0]
    grad = np.linspace(0.0, 1.0, hgt)[:, None, None]
    bg = np.concatenate([(0.01 + 0.05 * grad), (0.10 + 0.18 * grad), (0.20 + 0.25 * grad),
                         np.ones_like(grad)], axis=2)
    bg = np.broadcast_to(bg, a.shape)
    al = a[:, :, 3:4]
    return np.concatenate([a[:, :, :3] * al + bg[:, :, :3] * (1 - al), np.ones_like(al)], axis=2)


def render_previews(out_png, size, frames=(0, 6, 12, 18)):
    """Row 1: side and three-quarter view at rest. Row 2: top view at four animation frames."""
    import numpy as np
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            pass
    scene.render.resolution_x, scene.render.resolution_y = 480, 360
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Water")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.12, 0.22, 1)

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(30), math.radians(-20), 0)
    scene.collection.objects.link(sun)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    fill.data.energy, fill.data.size = 25 * (size / 0.25) ** 2, 0.6 * size / 0.25
    fill.location = (-0.4 * size / 0.25, -0.3 * size / 0.25, 0.3 * size / 0.25)
    fill.visible_camera = False
    scene.collection.objects.link(fill)

    target = bpy.data.objects.new("Target", None)
    scene.collection.objects.link(target)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    scene.camera = cam

    d = size / 0.25 * 0.6
    shots = [("side", (-d, 0, 0), 0), ("three_quarter", (-0.65 * d, -0.6 * d, 0.3 * d), 0)]
    shots += [(f"top_f{f}", (0, 0.001, d * 1.1), f) for f in frames]
    tiles = []
    tmp = os.path.join(os.path.dirname(out_png), "_preview_tmp.png")
    for name, loc, frame in shots:
        scene.frame_set(frame)
        cam.location = loc
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        tiles.append(_background(np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)))
        bpy.data.images.remove(im)
    os.remove(tmp)
    blank = _background(np.zeros_like(tiles[0]))
    row1 = np.concatenate([tiles[0], tiles[1], blank, blank], axis=1)
    row2 = np.concatenate(tiles[2:6], axis=1)
    sheet = np.concatenate([row2, row1], axis=0)       # image rows are stored bottom-up
    out = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    out.pixels = sheet.ravel().tolist()
    out.filepath_raw = out_png
    out.file_format = "PNG"
    out.save()
