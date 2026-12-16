
import bpy
import math
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs/head_motion"

OUTPUT.mkdir(parents=True, exist_ok=True)

SOURCE = ASSETS / "character_gesture_auto.blend"

DESTINATION = (
    ASSETS / "character_head_animated_A.blend"
)

PREVIEW = OUTPUT / "head_preview.png"

CHARACTER = "A"

# ===================================
# LOAD CHARACTER
# ===================================

bpy.ops.wm.open_mainfile(
    filepath=str(SOURCE)
)

scene = bpy.context.scene

scene.frame_set(scene.frame_start)

fps = scene.render.fps / scene.render.fps_base

# Preserve existing animation actions.

original_actions = {
    obj.name: obj.animation_data.action
    for obj in scene.objects
    if obj.animation_data
    and obj.animation_data.action
}

print("EXISTING ACTIONS:", len(original_actions))

# ===================================
# CREATE HEAD CONTROLLER
# ===================================

controller = bpy.data.objects.new(
    "Head_Motion_Controller",
    None
)

scene.collection.objects.link(controller)

controller.location = (0.0, 0.0, 2.65)

controller.empty_display_type = "PLAIN_AXES"
controller.empty_display_size = 0.25
controller.rotation_mode = "XYZ"

bpy.context.view_layer.update()

# ===================================
# IDENTIFY HEAD COMPONENTS
# ===================================

head_objects = []

for obj in list(scene.objects):

    if obj == controller:
        continue

    if obj.type not in {"MESH", "CURVE"}:
        continue

    name = obj.name

    is_head = (
        name == "Head"
        or name.startswith("Head_")
        or name.startswith("Left_Eye")
        or name.startswith("Right_Eye")
        or name in {
            "Left_Pupil",
            "Right_Pupil",
            "Mouth",
            "Tongue"
        }
    )

    if is_head:

        if obj.parent is not None:
            raise RuntimeError(
                f"Unexpected parent: {name}"
            )

        head_objects.append(obj)

if not head_objects:
    raise RuntimeError("No head objects found")

# ===================================
# SAFE PARENTING
# ===================================

# Keep existing local transforms and
# facial animation channels unchanged.

for obj in head_objects:

    obj.parent = controller

    obj.matrix_parent_inverse = (
        controller.matrix_world.inverted()
    )

    print("HEAD ATTACHED:", obj.name)

bpy.context.view_layer.update()

print("TOTAL HEAD COMPONENTS:", len(head_objects))

# ===================================
# SMOOTH TRANSITIONS
# ===================================

def smooth(x):

    x = max(0.0, min(1.0, x))

    return x * x * (3.0 - 2.0 * x)


def radians(value):

    return math.radians(value)

# ===================================
# SPEAKER HEAD MOTIONS
# ===================================

def talking(t):

    return (
        3.0 * math.sin(t * 5),
        2.0 * math.sin(t * 2),
        2.0 * math.sin(t * 3)
    )


def confused(t):

    return (
        2.0 * math.sin(t * 3),
        9.0 + 2.0 * math.sin(t * 2),
        2.0 * math.sin(t * 2.5)
    )


def angry(t):

    return (
        6.0 + 2.0 * math.sin(t * 6),
        2.0 * math.sin(t * 4),
        7.0 * math.sin(t * 6)
    )


def happy(t):

    return (
        -3.0 + 4.0 * math.sin(t * 5),
        3.0 * math.sin(t * 3),
        2.0 * math.sin(t * 2)
    )


def surprised(t):

    return (
        -9.0 * math.exp(-t * 1.5),
        2.0 * math.sin(t * 3),
        0.0
    )


def sad(t):

    return (
        10.0 + 1.5 * math.sin(t * 1.5),
        3.0,
        1.0 * math.sin(t * 2)
    )


def idle(t):

    return (
        0.8 * math.sin(t * 1.8),
        1.0 * math.sin(t * 1.3),
        0.8 * math.sin(t * 1.5)
    )

# ===================================
# LISTENER HEAD MOTIONS
# ===================================

def listen_neutral(t):

    return (
        5.0 * math.sin(t * 5),
        1.5,
        0.0
    )


def listen_confused(t):

    return (
        1.5 * math.sin(t * 3),
        -7.0,
        2.0 * math.sin(t * 3)
    )


def listen_defensive(t):

    return (
        -5.0,
        -2.0,
        5.0 * math.sin(t * 5)
    )


def listen_happy(t):

    return (
        5.0 * math.sin(t * 6),
        3.0,
        1.5 * math.sin(t * 3)
    )


def listen_surprised(t):

    return (
        -8.0 * math.exp(-t),
        2.0,
        0.0
    )


def listen_sad(t):

    return (
        5.0 + math.sin(t * 2),
        3.0,
        0.0
    )

# ===================================
# MOTION LIBRARY
# ===================================

MOTIONS = {
    "neutral": talking,
    "talking": talking,
    "confused": confused,
    "angry": angry,
    "happy": happy,
    "surprised": surprised,
    "sad": sad,
    "idle": idle,

    "listen_neutral": listen_neutral,
    "listen_confused": listen_confused,
    "listen_defensive": listen_defensive,
    "listen_happy": listen_happy,
    "listen_surprised": listen_surprised,
    "listen_sad": listen_sad
}

LISTENER_REACTIONS = {
    "neutral": "listen_neutral",
    "confused": "listen_confused",
    "angry": "listen_defensive",
    "happy": "listen_happy",
    "surprised": "listen_surprised",
    "sad": "listen_sad"
}

# ===================================
# LOAD STORY AND TIMELINE
# ===================================

story = json.loads(
    (ROOT / "outputs/stories/story.json")
    .read_text(encoding="utf-8-sig")
)

timeline = json.loads(
    (ROOT / "outputs/conversation_audio/timeline.json")
    .read_text(encoding="utf-8-sig")
)

if len(story["dialogue"]) != len(timeline):

    raise RuntimeError(
        "Story and timeline mismatch"
    )

segments = []

for line, timing in zip(
    story["dialogue"], timeline
):

    if line["speaker"] != timing["speaker"]:

        raise RuntimeError("Speaker mismatch")

    emotion = line.get("emotion", "neutral")

    start = float(timing["start"])
    end = float(timing["end"])

    if line["speaker"] == CHARACTER:

        motion = (
            emotion
            if emotion in MOTIONS
            else "talking"
        )

        role = "speaker"

    else:

        motion = LISTENER_REACTIONS.get(
            emotion,
            "listen_neutral"
        )

        start += 0.20

        end = min(end, start + 1.20)

        role = "listener"

    if end > start:

        segments.append({
            "start": start,
            "end": end,
            "motion": motion,
            "role": role
        })

        print(
            "HEAD MOTION:",
            role,
            motion,
            round(start, 2),
            round(end, 2)
        )

# ===================================
# SELECT ACTIVE MOTION
# ===================================

def select_motion(t):

    active = [
        segment
        for segment in segments
        if segment["start"] <= t <= segment["end"]
    ]

    if not active:

        return idle(t)

    segment = next(
        (
            s for s in active
            if s["role"] == "speaker"
        ),
        active[0]
    )

    local_time = t - segment["start"]

    remaining = segment["end"] - t

    weight = min(
        smooth(local_time / 0.25),
        smooth(remaining / 0.25)
    )

    if segment["role"] == "listener":

        weight *= 0.75

    target = MOTIONS[segment["motion"]](
        local_time
    )

    base = idle(t)

    # Blend idle and active motion.

    return tuple(
        a * (1.0 - weight) + b * weight
        for a, b in zip(base, target)
    )

# ===================================
# GENERATE HEAD KEYFRAMES
# ===================================

keyframe_count = 0

for frame in range(
    scene.frame_start,
    scene.frame_end + 1
):

    t = (
        frame - scene.frame_start
    ) / fps

    x, y, z = select_motion(t)

    controller.rotation_euler = (
        radians(x),
        radians(y),
        radians(z)
    )

    success = controller.keyframe_insert(
        data_path="rotation_euler",
        frame=frame
    )

    if not success:

        raise RuntimeError(
            f"Head keyframe failed: {frame}"
        )

    keyframe_count += 1

# ===================================
# VERIFY ANIMATION
# ===================================

if not controller.animation_data:

    raise RuntimeError(
        "Head animation missing"
    )

if not controller.animation_data.action:

    raise RuntimeError(
        "Head action missing"
    )

for name, action in original_actions.items():

    obj = bpy.data.objects.get(name)

    if (
        obj is None
        or obj.animation_data is None
        or obj.animation_data.action != action
    ):

        raise RuntimeError(
            f"Original animation lost: {name}"
        )

    print("PRESERVED ACTION:", name)

print("HEAD KEYFRAMES:", keyframe_count)

# ===================================
# SAVE AND PREVIEW
# ===================================

preview_frame = min(
    scene.frame_start + int(fps),
    scene.frame_end
)

scene.frame_set(preview_frame)

scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = "PNG"

scene.render.filepath = str(PREVIEW)

bpy.ops.wm.save_as_mainfile(
    filepath=str(DESTINATION)
)

bpy.ops.render.render(write_still=True)

print("=" * 50)
print("TOONFORGE HEAD MOTION SUCCESS")
print("Frames:", scene.frame_end)
print("Head components:", len(head_objects))
print("Preserved actions:", len(original_actions))
print("Head keyframes:", keyframe_count)
print("Character:", DESTINATION)
print("Preview:", PREVIEW)
print("=" * 50)
