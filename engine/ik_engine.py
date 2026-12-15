
import bpy
import math
import subprocess
from pathlib import Path
from mathutils import Vector

# ==========================================
# CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "assets/characters/character_rigged.blend"
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs"
FRAMES = OUTPUT / "ik_frames"

FPS = 24
DURATION = 10
TOTAL_FRAMES = FPS * DURATION

for folder in (ASSETS, OUTPUT, FRAMES):
    folder.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene
rig = bpy.data.objects["ToonForge_Rig"]

# Enable animated skeletal poses
print("Original pose mode:", rig.data.pose_position)
rig = bpy.data.objects["ToonForge_Rig"]

rig.data.pose_position = "POSE"

bpy.context.view_layer.update()

print("Updated pose mode:", rig.data.pose_position)

if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT")

rig.select_set(True)
bpy.context.view_layer.objects.active = rig

rig.animation_data_clear()

for bone in rig.pose.bones:
    bone.matrix_basis.identity()

bpy.context.view_layer.update()

# ==========================================
# MESH UTILITIES
# ==========================================

def bind_object(obj, bone_name):

    bpy.context.view_layer.update()

    world = obj.matrix_world.copy()

    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name

    bpy.context.view_layer.update()

    obj.matrix_world = world


def create_limb(name, start, end, radius, material):

    start = Vector(start)
    end = Vector(end)

    direction = end - start

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24,
        radius=radius,
        depth=direction.length,
        location=(start + end) / 2
    )

    obj = bpy.context.object
    obj.name = name

    obj.rotation_euler = (
        direction.to_track_quat("Z", "Y").to_euler()
    )

    obj.data.materials.append(material)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def create_joint(name, location, radius, material):

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24,
        ring_count=12,
        radius=radius,
        location=location
    )

    obj = bpy.context.object
    obj.name = name

    obj.data.materials.append(material)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


# ==========================================
# SPLIT LEGS
# ==========================================

for side, sign in [("Left", -1), ("Right", 1)]:

    old_leg = bpy.data.objects[f"{side}_Leg"]
    material = old_leg.data.materials[0]

    bpy.data.objects.remove(old_leg, do_unlink=True)

    hip = (sign * 0.24, 0, 1.35)
    knee = (sign * 0.24, -0.06, 0.8)
    ankle = (sign * 0.24, 0, 0.25)

    thigh = create_limb(
        f"{side}_Thigh_Mesh",
        hip,
        knee,
        0.075,
        material
    )

    shin = create_limb(
        f"{side}_Shin_Mesh",
        knee,
        ankle,
        0.075,
        material
    )

    joint = create_joint(
        f"{side}_Knee_Joint",
        knee,
        0.08,
        material
    )

    bind_object(thigh, f"{side}_Thigh")
    bind_object(shin, f"{side}_Shin")
    bind_object(joint, f"{side}_Shin")

    print(f"{side} leg successfully articulated")


# ==========================================
# IK CONTROLLER BONES
# ==========================================

bpy.ops.object.select_all(action="DESELECT")

rig.select_set(True)
bpy.context.view_layer.objects.active = rig

bpy.ops.object.mode_set(mode="EDIT")

bones = rig.data.edit_bones

for side, sign in [("Left", -1), ("Right", 1)]:

    target = bones.new(f"{side}_Foot_IK")

    target.head = (sign * 0.24, 0, 0.25)
    target.tail = (sign * 0.24, 0, 0.65)

    target.use_deform = False

    pole = bones.new(f"{side}_Knee_Pole")

    pole.head = (sign * 0.24, -1.5, 0.8)
    pole.tail = (sign * 0.24, -1.5, 1.1)

    pole.use_deform = False

bpy.ops.object.mode_set(mode="OBJECT")

# ==========================================
# IK CONSTRAINTS
# ==========================================

for side in ("Left", "Right"):

    shin = rig.pose.bones[f"{side}_Shin"]

    constraint = shin.constraints.new("IK")

    constraint.name = f"{side}_Leg_IK"
    constraint.target = rig
    constraint.subtarget = f"{side}_Foot_IK"

    constraint.pole_target = rig
    constraint.pole_subtarget = f"{side}_Knee_Pole"

    constraint.chain_count = 2
    constraint.use_stretch = False

    constraint.pole_angle = math.radians(90)

    rig.pose.bones[f"{side}_Thigh"].ik_stretch = 0
    shin.ik_stretch = 0

    foot = rig.pose.bones[f"{side}_Foot"]

    rotation = foot.constraints.new("COPY_ROTATION")
    rotation.target = rig
    rotation.subtarget = f"{side}_Foot_IK"
    rotation.target_space = "POSE"
    rotation.owner_space = "POSE"

    rotation.use_offset = False
    rotation.influence = 0

    print(f"{side} IK constraint created")


# ==========================================
# ANIMATION UTILITIES
# ==========================================

def move_bone_world(bone, offset):

    basis = bone.bone.matrix_local.to_3x3()

    bone.location = basis.inverted() @ Vector(offset)


def rotate_bone(name, x=0, y=0, z=0):

    bone = rig.pose.bones[name]

    bone.rotation_mode = "XYZ"
    bone.rotation_euler = (x, y, z)


def smooth(value):

    value = max(0, min(1, value))

    return value * value * (3 - 2 * value)


def reset_pose():

    for bone in rig.pose.bones:

        bone.rotation_mode = "XYZ"
        bone.rotation_euler = (0, 0, 0)
        bone.location = (0, 0, 0)


# ==========================================
# WALKING ENGINE
# ==========================================

def walk(t, strength=1):

    cycle = 2 * math.pi * t * 1.4

    for side, phase in [
        ("Left", cycle),
        ("Right", cycle + math.pi)
    ]:

        target = rig.pose.bones[f"{side}_Foot_IK"]

        stride = 0.32 * math.cos(phase) * strength

        lift = (
            0.22 * max(0, math.sin(phase))
            * strength
        )

        move_bone_world(
            target,
            (0, stride, lift)
        )

    swing = math.sin(cycle) * strength

    rotate_bone("Left_Upper_Arm", x=-0.25 * swing)
    rotate_bone("Right_Upper_Arm", x=0.25 * swing)

    pelvis = rig.pose.bones["Pelvis"]

    move_bone_world(
        pelvis,
        (
            0,
            0,
            -0.12 + 0.035 * abs(math.sin(cycle))
        )
    )

    rotate_bone(
        "Head",
        z=0.025 * swing
    )


# ==========================================
# IDLE ENGINE
# ==========================================

def idle(t):

    move_bone_world(
        rig.pose.bones["Pelvis"],
        (0, 0, -0.12 + 0.015 * math.sin(t * 3))
    )

    rotate_bone(
        "Head",
        z=0.035 * math.sin(t * 2)
    )


# ==========================================
# ANIMATION TIMELINE
# ==========================================

scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES

scene.render.fps = FPS
scene.render.fps_base = 1

for frame in range(1, TOTAL_FRAMES + 1):

    t = (frame - 1) / FPS

    reset_pose()

    if t < 2:

        idle(t)

    elif t < 8:

        local_t = t - 2

        strength = min(
            smooth(local_t / 0.5),
            smooth((6 - local_t) / 0.5)
        )

        walk(local_t, strength)

    else:

        idle(t - 8)

    for bone in rig.pose.bones:

        bone.keyframe_insert(
            data_path="location",
            frame=frame
        )

        bone.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )


# ==========================================
# CAMERA
# ==========================================

camera = scene.camera

camera.location = (5, -10, 3.2)

camera.rotation_euler = (
    Vector((0, 0, 2)) - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.ortho_scale = 5.8

# ==========================================
# RENDER SETTINGS
# ==========================================

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = "PNG"

scene.render.filepath = str(FRAMES / "frame_")

scene.frame_set(1)
scene.frame_set(1)

# Ensure body remains visible
for name in ("Body", "Body_Outline"):
    obj = bpy.data.objects.get(name)

    if obj:
        obj.hide_render = False
        obj.hide_viewport = False
        obj.hide_set(False)

bpy.context.view_layer.update()
# Restore body visibility
for name in ("Body", "Body_Outline"):
    obj = bpy.data.objects.get(name)

    if obj:
        obj.hide_render = False
        obj.hide_viewport = False
        obj.hide_set(False)

        print("Body diagnostic:", name)
        print("Parent bone:", obj.parent_bone)
        print("World location:", obj.matrix_world.translation)
        print("Scale:", obj.scale)
    else:
        print("MISSING OBJECT:", name)

bpy.context.view_layer.update()


destination = ASSETS / "character_ik.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("=" * 50)
print("TOONFORGE IK ENGINE CREATED")
print("Total bones:", len(rig.data.bones))
print("Saved:", destination)
print("=" * 50)

# ==========================================
# RENDER ANIMATION
# ==========================================

bpy.ops.render.render(animation=True)
# Quick IK preview at different walking poses
for frame in [60, 70, 80, 90, 100]:
    scene.frame_set(frame)

    bpy.context.view_layer.update()

    scene.render.filepath = str(
        OUTPUT / f"ik_pose_{frame}.png"
    )

    bpy.ops.render.render(write_still=True)

print("IK POSE PREVIEWS GENERATED")
raise SystemExit(0)

video = OUTPUT / "ik_test.mp4"

subprocess.run([
    "ffmpeg",
    "-y",
    "-framerate", str(FPS),
    "-start_number", "1",
    "-i", str(FRAMES / "frame_%04d.png"),
    "-frames:v", str(TOTAL_FRAMES),
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    str(video)
], check=True)

print("=" * 50)
print("TOONFORGE IK ANIMATION SUCCESS")
print("Video:", video)
print("=" * 50)
