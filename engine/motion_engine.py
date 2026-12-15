
import bpy
import math
import subprocess
from pathlib import Path
from mathutils import Vector

# ==============================
# CONFIGURATION
# ==============================

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "assets/characters/character_01.blend"
OUTPUT = ROOT / "outputs"
ASSETS = ROOT / "assets/animations"
FRAMES = OUTPUT / "motion_frames"

FPS = 24
DURATION = 10
TOTAL_FRAMES = FPS * DURATION

for folder in (OUTPUT, ASSETS, FRAMES):
    folder.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene


# ==============================
# CHARACTER CONTROLS
# ==============================

def attach(obj, parent):
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world


def pivot(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.location = location

    if parent:
        attach(obj, parent)

    return obj


def attach_parts(names, parent):
    for name in names:
        obj = bpy.data.objects.get(name)

        if obj is None:
            raise RuntimeError(f"Missing object: {name}")

        attach(obj, parent)


root = pivot("Motion_Root", (0, 0, 0))

meshes = [
    obj for obj in scene.objects
    if obj.type == "MESH" and obj.name != "Ground"
]

for obj in meshes:
    attach(obj, root)


# Head control

head = pivot("Head_Control", (0, 0, 2.5), root)

for obj in meshes:
    if any(word in obj.name.lower() for word in (
        "head", "eye", "pupil", "mouth", "tongue"
    )):
        attach(obj, head)


# Arm and leg controls

arms = {}
elbows = {}
legs = {}

for side, sign in [("Left", -1), ("Right", 1)]:

    arms[side] = pivot(
        f"{side}_Shoulder_Control",
        (sign * 0.4, 0, 2.3),
        root
    )

    elbows[side] = pivot(
        f"{side}_Elbow_Control",
        (sign * 0.85, 0, 1.85),
        arms[side]
    )

    attach_parts(
        [f"{side}_Upper_Arm"],
        arms[side]
    )

    attach_parts(
        [f"{side}_Forearm", f"{side}_Hand"],
        elbows[side]
    )

    legs[side] = pivot(
        f"{side}_Hip_Control",
        (sign * 0.24, 0, 1.35),
        root
    )

    attach_parts(
        [f"{side}_Leg", f"{side}_Shoe"],
        legs[side]
    )


mouth = bpy.data.objects["Mouth"]
tongue = bpy.data.objects["Tongue"]

mouth_scale = mouth.scale.copy()
tongue_scale = tongue.scale.copy()

controls = [
    root, head,
    *arms.values(),
    *elbows.values(),
    *legs.values()
]


# ==============================
# MOTION LIBRARY
# ==============================

def reset_pose():

    root.location = (0, 0, 0)

    for obj in controls:
        obj.rotation_euler = (0, 0, 0)

    mouth.scale = mouth_scale.copy()
    tongue.scale = tongue_scale.copy()


def smooth(value):

    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


def envelope(t, duration, fade=0.35):

    return min(
        smooth(t / fade),
        smooth((duration - t) / fade)
    )


def idle(t, strength=1):

    root.location.z = (
        0.025 * (1 - math.cos(t * 3))
        * strength
    )

    head.rotation_euler.y = (
        0.04 * math.sin(t * 2)
        * strength
    )


def walk(t, strength=1):

    cycle = 2 * math.pi * t * 1.5
    swing = math.sin(cycle) * strength

    legs["Left"].rotation_euler.x = 0.45 * swing
    legs["Right"].rotation_euler.x = -0.45 * swing

    arms["Left"].rotation_euler.x = -0.35 * swing
    arms["Right"].rotation_euler.x = 0.35 * swing

    root.location.z = (
        0.07 * abs(math.sin(cycle))
        * strength
    )

    head.rotation_euler.y = 0.04 * swing


def wave(t, strength=1):

    arms["Right"].rotation_euler.y = (
        -1.65 * strength
    )

    elbows["Right"].rotation_euler.y = (
        -0.45 + 0.35 * math.sin(t * 12)
    ) * strength

    head.rotation_euler.y = (
        0.08 * math.sin(t * 3)
        * strength
    )


def talk(t, strength=1):

    opening = (
        0.65 + 0.35 * math.sin(t * 18)
    )

    factor = 1 + (opening - 1) * strength

    mouth.scale.z = mouth_scale.z * factor
    tongue.scale.z = tongue_scale.z * factor

    head.rotation_euler.x = (
        0.05 * math.sin(t * 4)
        * strength
    )


def jump(t, duration=1.5):

    progress = max(0, min(1, t / duration))

    height = math.sin(math.pi * progress)

    root.location.z = 0.8 * height

    arms["Left"].rotation_euler.y = 0.9 * height
    arms["Right"].rotation_euler.y = -0.9 * height

    legs["Left"].rotation_euler.x = 0.15 * height
    legs["Right"].rotation_euler.x = -0.15 * height


# ==============================
# ANIMATION TIMELINE
# ==============================

scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES

scene.render.fps = FPS
scene.render.fps_base = 1

for frame in range(1, TOTAL_FRAMES + 1):

    t = (frame - 1) / FPS

    reset_pose()

    if t < 2:

        # 0-2 seconds: Idle
        idle(t, envelope(t, 2))

    elif t < 5:

        # 2-5 seconds: Walking
        local_t = t - 2
        walk(local_t, envelope(local_t, 3))

    elif t < 7:

        # 5-7 seconds: Waving and talking
        local_t = t - 5
        strength = envelope(local_t, 2)

        wave(local_t, strength)
        talk(local_t, strength)

    elif t < 8.5:

        # 7-8.5 seconds: Jumping
        jump(t - 7)

    else:

        # 8.5-10 seconds: Idle
        local_t = t - 8.5
        idle(local_t, envelope(local_t, 1.5))

    root.keyframe_insert(
        data_path="location",
        frame=frame
    )

    for obj in controls:
        obj.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

    for obj in (mouth, tongue):
        obj.keyframe_insert(
            data_path="scale",
            frame=frame
        )


# ==============================
# CAMERA AND RENDER SETTINGS
# ==============================

camera = scene.camera

camera.location = (3.0, -10, 3.5)

camera.rotation_euler = (
    Vector((0, 0, 2.3)) - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.ortho_scale = 6.2

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100

if hasattr(scene, "eevee"):
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16

scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(FRAMES / "frame_")

scene.frame_set(1)

blend_file = ASSETS / "character_motion.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_file)
)

print("MOTION ENGINE CREATED SUCCESSFULLY")
print("Rendering", TOTAL_FRAMES, "frames...")

bpy.ops.render.render(animation=True)


# ==============================
# VIDEO GENERATION
# ==============================

video = OUTPUT / "motion_test.mp4"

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
print("TOONFORGE MOTION ENGINE SUCCESS")
print("Video:", video)
print("Duration:", DURATION, "seconds")
print("=" * 50)
