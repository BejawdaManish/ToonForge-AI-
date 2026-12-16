
import bpy
import math
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs/gestures"

OUTPUT.mkdir(parents=True, exist_ok=True)

# ===================================
# ARGUMENTS
# ===================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "--gesture",
    choices=[
      "talking", "angry", "confused",
    "happy", "surprised", "sad",
    "idle", "auto"
    ],
    default="talking"
)

args = parser.parse_args(
    sys.argv[sys.argv.index("--") + 1:]
    if "--" in sys.argv else []
)

SOURCE = ASSETS / "character_emotion_animated_A.blend"

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene
scene.frame_set(scene.frame_start)

# ===================================
# HIERARCHICAL ARM CONTROLS
# ===================================

def attach(obj, parent):
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = parent
    bpy.context.view_layer.update()
    obj.matrix_world = world


def pivot(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)

    obj.location = location
    obj.empty_display_size = 0.15

    if parent:
        attach(obj, parent)

    return obj


arms = {}
elbows = {}
hands = {}

for side, sign in [("Left", -1), ("Right", 1)]:

    arms[side] = pivot(
        f"Gesture_{side}_Shoulder",
        (sign * 0.4, 0, 2.3)
    )

    elbows[side] = pivot(
        f"Gesture_{side}_Elbow",
        (sign * 0.85, 0, 1.85),
        arms[side]
    )

    hands[side] = pivot(
        f"Gesture_{side}_Wrist",
        (sign * 0.7, 0, 1.45),
        elbows[side]
    )

    for suffix, control in [
        ("Upper_Arm", arms[side]),
        ("Forearm", elbows[side]),
        ("Hand", hands[side])
    ]:
        name = f"{side}_{suffix}"
        obj = bpy.data.objects.get(name)

        if obj is None:
            raise RuntimeError(f"Missing mesh: {name}")

        attach(obj, control)

        print(f"ATTACHED: {name}")

controls = [
    *arms.values(),
    *elbows.values(),
    *hands.values()
]

# ===================================
# GESTURE LIBRARY
# ===================================

def reset_pose():
    for obj in controls:
        obj.rotation_euler = (0, 0, 0)


def talking(t, strength):

    swing = math.sin(t * 4.0)
    variation = math.sin(t * 2.3)

    arms["Right"].rotation_euler.y = (
        -0.35 - 0.20 * swing
    ) * strength

    arms["Left"].rotation_euler.y = (
        0.25 + 0.18 * variation
    ) * strength

    elbows["Right"].rotation_euler.x = (
        -0.55 - 0.30 * swing
    ) * strength

    elbows["Left"].rotation_euler.x = (
        -0.35 + 0.20 * variation
    ) * strength

    hands["Right"].rotation_euler.y = (
        0.15 * swing * strength
    )

    hands["Left"].rotation_euler.y = (
        -0.15 * variation * strength
    )


def angry(t, strength):

    pulse = math.sin(t * 8)
    emphasis = math.sin(t * 4)

    for side, sign in [("Left", -1), ("Right", 1)]:

        arms[side].rotation_euler.y = (
            -sign * (0.55 + 0.18 * pulse)
        ) * strength

        elbows[side].rotation_euler.x = (
            -0.85 - 0.30 * emphasis
        ) * strength

        hands[side].rotation_euler.x = (
            0.20 * pulse * strength
        )


def confused(t, strength):

    shrug = math.sin(t * 3)
    wrist = math.sin(t * 4.5)

    for side, sign in [("Left", -1), ("Right", 1)]:

        arms[side].rotation_euler.y = (
            -sign * (0.55 + 0.15 * shrug)
        ) * strength

        elbows[side].rotation_euler.y = (
            -sign * (0.90 + 0.25 * shrug)
        ) * strength

        hands[side].rotation_euler.y = (
            -sign * (0.15 + 0.18 * wrist)
        ) * strength


def happy(t, strength):

    bounce = math.sin(t * 5)

    for side, sign in [("Left", -1), ("Right", 1)]:

        arms[side].rotation_euler.y = (
            -sign * (0.75 + 0.20 * bounce)
        ) * strength

        elbows[side].rotation_euler.y = (
            -sign * (0.65 + 0.25 * bounce)
        ) * strength

        hands[side].rotation_euler.x = (
            0.15 * bounce * strength
        )


def surprised(t, strength):

    reaction = math.sin(t * 5)
    recovery = math.sin(t * 2.5)

    for side, sign in [("Left", -1), ("Right", 1)]:

        arms[side].rotation_euler.y = (
            -sign * (0.85 + 0.12 * recovery)
        ) * strength

        elbows[side].rotation_euler.y = (
            -sign * (1.65 + 0.20 * reaction)
        ) * strength

        hands[side].rotation_euler.y = (
            sign * (0.20 + 0.12 * reaction)
        ) * strength


def sad(t, strength):

    slow = math.sin(t * 1.5)

    for side, sign in [("Left", -1), ("Right", 1)]:

        arms[side].rotation_euler.y = (
            sign * (0.12 + 0.05 * slow)
        ) * strength

        elbows[side].rotation_euler.y = (
            -sign * (0.25 + 0.08 * slow)
        ) * strength

        hands[side].rotation_euler.x = (
            0.06 * slow * strength
        )


def idle(t, strength):

    sway = math.sin(t * 1.8)
    subtle = math.sin(t * 2.7)

    arms["Left"].rotation_euler.x = (
        0.035 * sway * strength
    )

    arms["Right"].rotation_euler.x = (
        -0.035 * sway * strength
    )

    elbows["Left"].rotation_euler.x = (
        0.04 * subtle * strength
    )

    elbows["Right"].rotation_euler.x = (
        -0.04 * subtle * strength
    )

    hands["Left"].rotation_euler.y = (
        0.03 * sway * strength
    )

    hands["Right"].rotation_euler.y = (
        -0.03 * sway * strength
    )

# ===================================
# INDEPENDENT LISTENER REACTIONS
# ===================================

def listen_neutral(t, strength):

    idle(t, strength)

    arms["Right"].rotation_euler.y = (
        -0.08 * strength
    )

    elbows["Right"].rotation_euler.y = (
        -0.18 * strength
    )


def listen_confused(t, strength):

    wave = math.sin(t * 3.0)

    arms["Right"].rotation_euler.y = (
        -0.35 * strength
    )

    elbows["Right"].rotation_euler.y = (
        -0.65 * strength
    )

    hands["Right"].rotation_euler.y = (
        0.15 * wave * strength
    )

    arms["Left"].rotation_euler.y = (
        0.10 * strength
    )


def listen_surprised(t, strength):

    for side, sign in [("Left", -1), ("Right", 1)]:

        arms[side].rotation_euler.y = (
            -sign * 0.45 * strength
        )

        elbows[side].rotation_euler.y = (
            -sign * 1.10 * strength
        )

        hands[side].rotation_euler.x = (
            0.12 * math.sin(t * 5) * strength
        )


def listen_defensive(t, strength):

    arms["Left"].rotation_euler.y = (
        0.35 * strength
    )

    elbows["Left"].rotation_euler.y = (
        0.85 * strength
    )

    arms["Right"].rotation_euler.y = (
        -0.20 * strength
    )

    elbows["Right"].rotation_euler.y = (
        -0.55 * strength
    )


def listen_happy(t, strength):

    bounce = math.sin(t * 4)

    arms["Right"].rotation_euler.y = (
        -0.30 * strength
    )

    elbows["Right"].rotation_euler.y = (
        -0.65 * strength
    )

    hands["Right"].rotation_euler.y = (
        0.18 * bounce * strength
    )


def listen_sad(t, strength):

    idle(t, strength)

    elbows["Left"].rotation_euler.y = (
        0.20 * strength
    )

    elbows["Right"].rotation_euler.y = (
        -0.15 * strength
    )


LISTENER_REACTIONS = {
    "neutral": "listen_neutral",
    "confused": "listen_confused",
    "surprised": "listen_surprised",
    "angry": "listen_defensive",
    "happy": "listen_happy",
    "sad": "listen_sad"
}



GESTURES = {
    "talking": talking,
    "angry": angry,
    "confused": confused,
    "happy": happy,
    "surprised": surprised,
    "sad": sad,
    "idle": idle,

    "listen_neutral": listen_neutral,
    "listen_confused": listen_confused,
    "listen_surprised": listen_surprised,
    "listen_defensive": listen_defensive,
    "listen_happy": listen_happy,
    "listen_sad": listen_sad
}


# ===================================
# SMOOTH TRANSITIONS
# ===================================

def smooth(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)

import json

segments = []

CHARACTER = "A"

REACTION_DELAY = 0.20
REACTION_DURATION = 1.20

if args.gesture == "auto":

    story = json.loads(
        (ROOT / "outputs/stories/story.json")
        .read_text(encoding="utf-8-sig")
    )

    timeline = json.loads(
        (ROOT / "outputs/conversation_audio/timeline.json")
        .read_text(encoding="utf-8-sig")
    )

    if len(story["dialogue"]) != len(timeline):
        raise RuntimeError("Story and timeline mismatch")

    for line, timing in zip(story["dialogue"], timeline):

        if line["speaker"] != timing["speaker"]:
            raise RuntimeError("Speaker mismatch")

        emotion = line.get("emotion", "neutral")

        start = float(timing["start"])
        end = float(timing["end"])

        if line["speaker"] == CHARACTER:

            gesture = (
                emotion if emotion in GESTURES
                else "talking"
            )

            segments.append({
                "start": start,
                "end": end,
                "gesture": gesture,
                "role": "speaker"
            })

            print("SPEAKER GESTURE:", gesture)

        else:

            reaction = LISTENER_REACTIONS.get(
                emotion,
                "listen_neutral"
            )

            reaction_start = start + REACTION_DELAY

            reaction_end = min(
                end,
                reaction_start + REACTION_DURATION
            )

            if reaction_end > reaction_start:

                segments.append({
                    "start": reaction_start,
                    "end": reaction_end,
                    "gesture": reaction,
                    "role": "listener"
                })

                print("LISTENER REACTION:", reaction)

    segments.sort(key=lambda s: s["start"])


def select_gesture(t):

    active = [
        segment for segment in segments
        if segment["start"] <= t <= segment["end"]
    ]

    if active:

        # Speaking takes priority over listening.
        segment = next(
            (
                s for s in active
                if s["role"] == "speaker"
            ),
            active[0]
        )

        start = segment["start"]
        end = segment["end"]

        strength = min(
            smooth((t - start) / 0.25),
            smooth((end - t) / 0.25)
        )

        if segment["role"] == "listener":
            strength *= 0.75

        return segment["gesture"], strength

    return "idle", 1.0

fps = scene.render.fps / scene.render.fps_base

duration = (
    scene.frame_end - scene.frame_start
) / fps

keyframe_count = 0

for frame in range(
    scene.frame_start,
    scene.frame_end + 1
):

    t = (frame - scene.frame_start) / fps

    strength = min(
        smooth(t / 0.4),
        smooth((duration - t) / 0.4)
    )

    reset_pose()

    if args.gesture == "auto":

        gesture, weight = select_gesture(t)

        GESTURES[gesture](t, weight * strength)

    else:

        GESTURES[args.gesture](t, strength)

    # Insert keyframes for every controller
    # in both automatic and manual modes.

    for obj in controls:

        success = obj.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        if not success:
            raise RuntimeError(
                f"Keyframe failed: {obj.name}, frame {frame}"
            )

        keyframe_count += 1

# Verify animation data before saving.

for obj in controls:

    if obj.animation_data is None:
        raise RuntimeError(
            f"Missing animation: {obj.name}"
        )

    if obj.animation_data.action is None:
        raise RuntimeError(
            f"Missing action: {obj.name}"
        )

    print("ANIMATION VERIFIED:", obj.name)

print("TOTAL KEYFRAME INSERTIONS:", keyframe_count)
print("GESTURE KEYFRAME GENERATION SUCCESS")

# ===================================
# PREVIEW CAMERA
# ===================================

from mathutils import Vector

camera = scene.camera

camera.location = (0, -10, 2.8)

camera.rotation_euler = (
    Vector((0, 0, 2.0)) - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 7.2

scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = "PNG"

preview_frame = min(
    scene.frame_start + int(fps),
    scene.frame_end
)

scene.frame_set(preview_frame)

# ===================================
# SAVE AND RENDER
# ===================================

destination = ASSETS / (
    f"character_gesture_{args.gesture}.blend"
)

preview = OUTPUT / (
    f"gesture_{args.gesture}_preview.png"
)

scene.render.filepath = str(preview)

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

bpy.ops.render.render(write_still=True)

print("=" * 50)
print("TOONFORGE GESTURE ENGINE SUCCESS")
print("Gesture:", args.gesture)
print("Frames:", scene.frame_end)
print("Character:", destination)
print("Preview:", preview)
print("=" * 50)
