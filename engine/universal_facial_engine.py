
import bpy
import sys
import math
import json
import argparse

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers,
    create_controller,
    attach
)

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/universal_facial"

FPS = 30

# ===================================
# EMOTION LIBRARY
# ===================================

EMOTIONS = {
    "neutral":   (1.00, 0, 0, 0, 0),
    "happy":     (0.80, -8, 8, 0.04, 0.04),
    "angry":     (0.72, 25, -25, -0.07, -0.07),
    "sad":       (0.85, -25, 25, 0.03, 0.03),
    "surprised": (1.20, 0, 0, 0.08, 0.08),
    "confused":  (0.95, -15, -10, 0.08, -0.03)
}

NEUTRAL = EMOTIONS["neutral"]

# ===================================
# GEOMETRY UTILITIES
# ===================================

def geometry_center(obj):

    bpy.context.view_layer.update()

    points = [
        obj.matrix_world @ Vector(point)
        for point in obj.bound_box
    ]

    return sum(
        points,
        Vector((0, 0, 0))
    ) / len(points)


def smoothstep(value):

    value = max(0.0, min(1.0, value))

    return value * value * (3 - 2 * value)


def blend(a, b, weight):

    return tuple(
        x + (y - x) * weight
        for x, y in zip(a, b)
    )


# ===================================
# BUILD FACIAL CONTROLLERS
# ===================================

def build_face(scene, rig):

    head = rig["head"]

    eyes = {}
    brows = {}

    original = {}

    for side in ["Left", "Right"]:

        eye_names = [
            f"{side}_Eye",
            f"{side}_Eye_White",
            f"{side}_Eye_Iris",
            f"{side}_Pupil",
            f"{side}_Eye_Highlight"
        ]

        brow_name = f"Head_{side}_Eyebrow"

        for name in eye_names + [brow_name]:

            obj = scene.objects.get(name)

            if obj is None:

                raise RuntimeError(
                    f"Missing facial object: {name}"
                )

            original[name] = obj.matrix_world.copy()

        eye = scene.objects[eye_names[0]]

        eye_control = create_controller(
            scene,
            f"Face_{side}_Eye_Controller",
            geometry_center(eye),
            head,
            size=0.08
        )

        for name in eye_names:

            attach(
                scene.objects[name],
                eye_control
            )

        eyes[side] = {
            "controller": eye_control,
            "objects": eye_names
        }

        brow = scene.objects[brow_name]

        brow_control = create_controller(
            scene,
            f"Face_{side}_Brow_Controller",
            geometry_center(brow),
            head,
            size=0.08
        )

        attach(brow, brow_control)

        brows[side] = {
            "controller": brow_control,
            "location": brow_control.location.copy(),
            "object": brow
        }

    bpy.context.view_layer.update()

    # Verify neutral face geometry remains unchanged.

    maximum_error = 0.0

    for name, before in original.items():

        after = scene.objects[name].matrix_world

        error = max(
            abs(before[r][c] - after[r][c])
            for r in range(4)
            for c in range(4)
        )

        maximum_error = max(maximum_error, error)

        if error > 0.0001:

            raise RuntimeError(
                f"Facial rest pose changed: {name}"
            )

    # Base head height is 1.56 Blender units.
    # Adapt eyebrow displacement to head size.

    head_height = scene.objects["Head"].dimensions.z

    lift_scale = head_height / 1.56

    print("FACIAL CONTROLLERS: 4")
    print("FACIAL OBJECTS:", len(original))
    print("FACIAL REST ERROR:", maximum_error)
    print("EYEBROW LIFT SCALE:", round(lift_scale, 4))

    return {
        "eyes": eyes,
        "brows": brows,
        "lift_scale": lift_scale
    }


# ===================================
# APPLY FACIAL EXPRESSION
# ===================================

def apply_expression(face, config, blink=1.0):

    eye_factor = max(
        0.05,
        config[0] * blink
    )

    for index, side in enumerate(["Left", "Right"]):

        eye = face["eyes"][side]["controller"]

        eye.scale = (
            1.0,
            1.0,
            eye_factor
        )

        brow_data = face["brows"][side]

        brow = brow_data["controller"]

        brow.rotation_euler = (
            0,
            math.radians(config[index + 1]),
            0
        )

        brow.location = brow_data["location"].copy()

        brow.location.z += (
            config[index + 3]
            * face["lift_scale"]
        )

    bpy.context.view_layer.update()


# ===================================
# AUTOMATIC BLINKING
# ===================================

def blink_at(t):

    return 0.07 + 0.93 * min(
        1.0,
        abs((t + 1.1) % 3.2 - 1.6) / 0.12
    )


# ===================================
# FACIAL KEYFRAMES
# ===================================

def insert_face_keyframes(face, frame):

    for side in ["Left", "Right"]:

        eye = face["eyes"][side]["controller"]
        brow = face["brows"][side]["controller"]

        channels = [
            (eye, "scale"),
            (brow, "location"),
            (brow, "rotation_euler")
        ]

        for obj, channel in channels:

            if not obj.keyframe_insert(
                data_path=channel,
                frame=frame
            ):

                raise RuntimeError(
                    f"Keyframe failed: {obj.name}"
                )


# ===================================
# AUTOMATED FACIAL TESTS
# ===================================

def verify_face(scene, face):

    apply_expression(face, NEUTRAL)

    mouth_before = (
        scene.objects["Mouth"].matrix_world.copy()
    )

    head_before = (
        scene.objects["Head"].matrix_world.copy()
    )

    for emotion, config in EMOTIONS.items():

        apply_expression(face, config)

        for index, side in enumerate(["Left", "Right"]):

            eye = face["eyes"][side]["controller"]

            brow = face["brows"][side]["controller"]

            if abs(eye.scale.z - config[0]) > 0.0001:

                raise RuntimeError(
                    f"Eye scale failed: {emotion}"
                )

            expected = math.radians(config[index + 1])

            if abs(
                brow.rotation_euler.y - expected
            ) > 0.0001:

                raise RuntimeError(
                    f"Eyebrow rotation failed: {emotion}"
                )

            expected_lift = (
                face["brows"][side]["location"].z
                + config[index + 3] * face["lift_scale"]
            )

            if abs(
                brow.location.z - expected_lift
            ) > 0.0001:

                raise RuntimeError(
                    f"Eyebrow lift failed: {emotion}"
                )

        for name, before in [
            ("Mouth", mouth_before),
            ("Head", head_before)
        ]:

            after = scene.objects[name].matrix_world

            error = max(
                abs(before[r][c] - after[r][c])
                for r in range(4)
                for c in range(4)
            )

            if error > 0.0001:

                raise RuntimeError(
                    f"Unexpected movement: {name}"
                )

        print("EXPRESSION PASSED:", emotion)

    # Verify actual eye geometry compresses during blinking.

    apply_expression(face, NEUTRAL)

    heights = {
        side: scene.objects[f"{side}_Eye"].dimensions.z
        for side in ["Left", "Right"]
    }

    apply_expression(
        face,
        NEUTRAL,
        blink=0.07
    )

    for side in ["Left", "Right"]:

        height = scene.objects[f"{side}_Eye"].dimensions.z

        if height >= heights[side] * 0.15:

            raise RuntimeError(
                f"Blink geometry failed: {side}"
            )

    print("BLINK TEST: PASSED")

    apply_expression(face, NEUTRAL)

    print("MOUTH PRESERVATION: PASSED")
    print("HEAD STABILITY: PASSED")
    print("FACIAL COMPATIBILITY: PASSED")


# ===================================
# EXPRESSION DEMO
# ===================================

def create_demo(scene, face):

    emotions = list(EMOTIONS)

    frames_per_emotion = 60

    total = len(emotions) * frames_per_emotion

    scene.frame_start = 1
    scene.frame_end = total

    scene.render.fps = FPS
    scene.render.fps_base = 1

    for frame in range(1, total + 1):

        index = (frame - 1) // frames_per_emotion

        local = (frame - 1) % frames_per_emotion

        emotion = emotions[index]

        weight = min(
            smoothstep(local / 8),
            smoothstep((59 - local) / 8)
        )

        config = blend(
            NEUTRAL,
            EMOTIONS[emotion],
            weight
        )

        t = (frame - 1) / FPS

        apply_expression(
            face,
            config,
            blink_at(t)
        )

        insert_face_keyframes(face, frame)

    scene.frame_set(1)

    print("DEMO FRAMES:", total)
    print("DEMO DURATION:", total / FPS)


# ===================================
# STORY-DRIVEN EXPRESSIONS
# ===================================

def create_story_animation(scene, face, speaker):

    story = json.loads(
        (ROOT / "outputs/stories/story.json")
        .read_text(encoding="utf-8-sig")
    )

    timeline = json.loads(
        (ROOT / "outputs/conversation_audio/timeline.json")
        .read_text(encoding="utf-8-sig")
    )

    dialogue = story["dialogue"]

    if not timeline or len(dialogue) != len(timeline):

        raise RuntimeError("Story timeline mismatch")

    segments = []

    for line, timing in zip(dialogue, timeline):

        if line["speaker"] != timing["speaker"]:

            raise RuntimeError("Speaker mismatch")

        start = float(timing["start"])
        end = float(timing["end"])

        if not (
            math.isfinite(start)
            and math.isfinite(end)
            and 0 <= start < end
        ):

            raise ValueError("Invalid dialogue timing")

        if line["speaker"] == speaker:

            emotion = line.get("emotion", "neutral")

            segments.append({
                "start": start,
                "end": end,
                "emotion": emotion
            })

            print("SPEAKER EMOTION:", emotion)

    if not segments:

        raise ValueError(f"Speaker not found: {speaker}")

    total = math.ceil(
        max(float(t["end"]) for t in timeline) * FPS
    ) + 11

    scene.frame_start = 1
    scene.frame_end = total
    scene.render.fps = FPS
    scene.render.fps_base = 1

    for frame in range(1, total + 1):

        t = (frame - 1) / FPS

        config = NEUTRAL

        for segment in segments:

            start = segment["start"]
            end = segment["end"]

            if start <= t <= end:

                weight = min(
                    smoothstep((t - start) / 0.18),
                    smoothstep((end - t) / 0.18)
                )

                target = EMOTIONS.get(
                    segment["emotion"],
                    NEUTRAL
                )

                config = blend(
                    NEUTRAL,
                    target,
                    weight
                )

                break

        apply_expression(
            face,
            config,
            blink_at(t)
        )

        insert_face_keyframes(face, frame)

    scene.frame_set(1)

    print("STORY ANIMATION FRAMES:", total)


# ===================================
# CLOSE-UP CAMERA
# ===================================

def configure_camera(scene):

    camera = scene.camera

    if camera is None:

        raise RuntimeError("Camera missing")

    center = geometry_center(
        scene.objects["Head"]
    )

    camera.location = (
        center.x,
        -10,
        center.z
    )

    camera.rotation_euler = (
        center - camera.location
    ).to_track_quat("-Z", "Y").to_euler()

    camera.data.type = "ORTHO"

    camera.data.ortho_scale = max(
        scene.objects["Head"].dimensions.z * 1.9,
        scene.objects["Head"].dimensions.x * 2.3
    )

    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100


# ===================================
# PROCESS CHARACTER
# ===================================

def process_character(path, args):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    verify_face(scene, face)

    scene["universal_facial_controllers"] = True

    if args.demo:

        create_demo(scene, face)

    elif args.story:

        create_story_animation(
            scene,
            face,
            args.speaker
        )

    if args.save:

        configure_camera(scene)

        OUTPUT.mkdir(
            parents=True,
            exist_ok=True
        )

        suffix = (
            f"story_{args.speaker}"
            if args.story else
            "demo" if args.demo else
            "controlled"
        )

        destination = OUTPUT / (
            f"{path.stem}_facial_{suffix}.blend"
        )

        bpy.context.preferences.filepaths.save_version = 0

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        print("SAVED:", destination)


# ===================================
# COMMAND LINE
# ===================================

def main():

    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group(
        required=True
    )

    group.add_argument("--character")
    group.add_argument("--all", action="store_true")

    parser.add_argument("--save", action="store_true")

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--story", action="store_true")

    parser.add_argument("--speaker", default="A")

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    if (args.demo or args.story) and not args.save:

        parser.error("--demo and --story require --save")

    paths = sorted(ASSETS.glob("*.blend"))

    if args.character:

        paths = [
            path for path in paths
            if path.stem == args.character
        ]

    if not paths:

        raise RuntimeError("No matching characters")

    passed = 0
    failed = 0

    for path in paths:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)
        print("=" * 60)

        try:

            process_character(path, args)

            passed += 1

        except Exception as error:

            failed += 1

            print("FAILED:", error)

    print("\n" + "=" * 60)
    print("TOONFORGE FACIAL SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(paths))
    print("PASSED:", passed)
    print("FAILED:", failed)

    if failed:

        raise RuntimeError("Facial compatibility failed")

    print("TOONFORGE UNIVERSAL FACIAL SUCCESS")


if __name__ == "__main__":

    main()
