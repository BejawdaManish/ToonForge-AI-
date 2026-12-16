
import bpy
import json
import math
import sys
import argparse
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs"

STORY = OUTPUT / "stories/story.json"
TIMELINE = OUTPUT / "conversation_audio/timeline.json"

argv = sys.argv
argv = argv[argv.index("--") + 1:] if "--" in argv else []

parser = argparse.ArgumentParser()
parser.add_argument("--speaker", choices=["A", "B"], default="A")
args = parser.parse_args(argv)

FPS = 30

# ===================================
# LOAD STORY AND TIMELINE
# ===================================

story = json.loads(STORY.read_text(encoding="utf-8-sig"))
timeline = json.loads(TIMELINE.read_text(encoding="utf-8-sig"))

dialogue = story["dialogue"]

if len(dialogue) != len(timeline):
    raise RuntimeError("Story and timeline lengths differ")

segments = []

for line, timing in zip(dialogue, timeline):

    if line["speaker"] != timing["speaker"]:
        raise RuntimeError("Speaker mismatch")

    segments.append({
        "speaker": line["speaker"],
        "emotion": line.get("emotion", "neutral"),
        "start": timing["start"],
        "end": timing["end"]
    })

# ===================================
# LOAD ADVANCED CHARACTER
# ===================================

source = ASSETS / "character_side_swept_gamer.blend"

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene

# ===================================
# EMOTION CONFIGURATION
# ===================================

# Eye scale, eyebrow angles, eyebrow lift

EMOTIONS = {
    "neutral": (1.0, 0, 0, 0, 0),
    "happy": (0.80, -8, 8, 0.04, 0.04),
    "angry": (0.72, 25, -25, -0.07, -0.07),
    "sad": (0.85, -25, 25, 0.03, 0.03),
    "surprised": (1.20, 0, 0, 0.08, 0.08),
    "confused": (0.95, -15, -10, 0.08, -0.03)
}

NEUTRAL = EMOTIONS["neutral"]

# ===================================
# STORE ORIGINAL FACE TRANSFORMS
# ===================================

eyes = {}
brows = {}

for side in ["Left", "Right"]:

    center = bpy.data.objects[f"{side}_Eye"].location.z

    for suffix in [
        "Eye",
        "Eye_White",
        "Eye_Iris",
        "Pupil",
        "Eye_Highlight"
    ]:

        obj = bpy.data.objects[f"{side}_{suffix}"]

        obj.animation_data_clear()

        eyes[obj.name] = {
            "scale": obj.scale.copy(),
            "location": obj.location.copy(),
            "center": center
        }

    brow = bpy.data.objects[f"Head_{side}_Eyebrow"]

    brow.animation_data_clear()

    brows[side] = {
        "object": brow,
        "location": brow.location.copy(),
        "rotation": brow.rotation_euler.copy()
    }

# ===================================
# SMOOTH TRANSITIONS
# ===================================

def smoothstep(value):

    value = max(0.0, min(1.0, value))

    return value * value * (3 - 2 * value)


def blend(a, b, weight):

    return tuple(
        x + (y - x) * weight
        for x, y in zip(a, b)
    )


def emotion_at(t):

    transition = 0.18

    for segment in segments:

        if segment["speaker"] != args.speaker:
            continue

        start = segment["start"]
        end = segment["end"]

        if start <= t <= end:

            target = EMOTIONS.get(
                segment["emotion"],
                NEUTRAL
            )

            fade_in = smoothstep(
                (t - start) / transition
            )

            fade_out = smoothstep(
                (end - t) / transition
            )

            weight = min(fade_in, fade_out)

            return blend(
                NEUTRAL,
                target,
                weight
            )

    return NEUTRAL

# ===================================
# APPLY FACIAL ANIMATION
# ===================================

def animate_face(frame, config, blink):

    eye_factor = config[0] * blink

    for name, base in eyes.items():

        obj = bpy.data.objects[name]

        obj.scale = base["scale"].copy()
        obj.scale.z *= eye_factor

        obj.location = base["location"].copy()

        center = base["center"]

        obj.location.z = (
            center
            + (base["location"].z - center)
            * eye_factor
        )

        obj.keyframe_insert(
            data_path="scale",
            frame=frame
        )

        obj.keyframe_insert(
            data_path="location",
            frame=frame
        )

    for i, side in enumerate(["Left", "Right"]):

        base = brows[side]
        obj = base["object"]

        obj.rotation_euler = base["rotation"].copy()

        obj.rotation_euler.y += math.radians(
            config[i + 1]
        )

        obj.location = base["location"].copy()
        obj.location.z += config[i + 3]

        obj.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        obj.keyframe_insert(
            data_path="location",
            frame=frame
        )

# ===================================
# GENERATE ANIMATION
# ===================================

TOTAL = math.ceil(
    max(s["end"] for s in segments) * FPS
) + 11

scene.frame_start = 1
scene.frame_end = TOTAL
scene.render.fps = FPS
scene.render.fps_base = 1

for frame in range(1, TOTAL + 1):

    t = (frame - 1) / FPS

    config = emotion_at(t)

    blink = 0.07 + 0.93 * min(
        1,
        abs((t + 1.1) % 3.2 - 1.6) / 0.12
    )

    animate_face(frame, config, blink)

# ===================================
# CAMERA
# ===================================

camera = scene.camera

camera.location = (0, -10, 3.25)

camera.rotation_euler = (
    Vector((0, 0, 3.25)) - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 3.5

scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.image_settings.file_format = "PNG"

# ===================================
# SAVE ANIMATED CHARACTER
# ===================================

destination = ASSETS / (
    f"character_emotion_animated_{args.speaker}.blend"
)

scene.frame_set(1)

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

# ===================================
# RENDER ONE IMAGE PER DIALOGUE
# ===================================

for i, segment in enumerate(segments):

    if segment["speaker"] != args.speaker:
        continue

    midpoint = (
        segment["start"] + segment["end"]
    ) / 2

    frame = int(midpoint * FPS) + 1

    scene.frame_set(frame)

    preview = OUTPUT / (
        f"emotion_{args.speaker}_{i}_"
        f"{segment['emotion']}.png"
    )

    scene.render.filepath = str(preview)

    bpy.ops.render.render(write_still=True)

    print(
        "EMOTION:",
        segment["emotion"],
        "| FRAME:",
        frame
    )

print("=" * 50)
print("TOONFORGE EMOTION ANIMATION SUCCESS")
print("Speaker:", args.speaker)
print("Frames:", TOTAL)
print("Character:", destination)
print("=" * 50)
