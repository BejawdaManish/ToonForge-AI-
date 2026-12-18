import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from body_controller_engine import build_body_controllers

from universal_facial_engine import (
    build_face,
    insert_face_keyframes,
    blink_at,
    NEUTRAL
)

from universal_lipsync_engine import (
    build_mouth,
    apply_mouth
)

from personality_engine import load_profile
from listener_reaction_scheduler import ListenerReactionScheduler
from listener_coordination_engine import ListenerCoordinationEngine


OUTPUT = ROOT / "outputs/listener_reactions"
OUTPUT.mkdir(parents=True, exist_ok=True)

TEMPLATES = ROOT / "assets/characters/templates"

FPS = 30
TOLERANCE = 0.0001

CASES = (
    ("Hello everyone!", "happy"),
    ("How does this work?", "confused"),
    ("Let me explain this.", "neutral"),
    ("I disagree with you.", "angry"),
    ("This is amazing!", "happy"),
    ("I can't believe it!", "surprised"),
    ("I am sorry.", "sad"),
    ("Thank you.", "happy"),
    ("See you tomorrow.", "neutral")
)

TOTAL_FRAMES = len(CASES) * 90

started = time.perf_counter()

checks = {
    "frame_checks": 0,
    "head_checks": 0,
    "torso_checks": 0,
    "facial_checks": 0,
    "protected_checks": 0,
    "playback_checks": 0,
    "keyframe_insertions": 0
}

maximum_error = 0.0

results = []


def verify(actual, expected):

    global maximum_error

    error = max(
        abs(a - b)
        for a, b in zip(actual, expected)
    )

    maximum_error = max(maximum_error, error)

    assert error <= TOLERANCE, error


def snapshot(obj):

    return (
        tuple(obj.location)
        + tuple(obj.rotation_euler)
        + tuple(obj.scale)
    )


templates = sorted(TEMPLATES.glob("*.blend"))

assert len(templates) == 11

for template in templates:

    character = template.stem

    print("\nCHARACTER:", character)

    bpy.ops.wm.open_mainfile(
        filepath=str(template)
    )

    scene = bpy.context.scene

    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES

    scene.frame_set(1)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    mouth = build_mouth(scene, rig)

    build_body_controllers(scene, rig)

    profile = load_profile(character)

    scheduler = ListenerReactionScheduler(profile)

    engine = ListenerCoordinationEngine(profile)

    head = rig["head"]
    torso = rig["torso"]

    base_head = tuple(head.rotation_euler)
    base_torso = tuple(torso.rotation_euler)

    protected = [
        rig["root"],
        rig["pelvis"],
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values(),
        mouth["controller"],
        mouth["tongue_controller"]
    ]

    animated = [head, torso]

    for side in ("Left", "Right"):

        animated.append(
            face["eyes"][side]["controller"]
        )

        animated.append(
            face["brows"][side]["controller"]
        )

    expected = {}

    peak_head = 0.0
    peak_torso = 0.0
    peak_face = 0.0

    for event_id, (dialogue, emotion) in enumerate(CASES):

        start = event_id * 3.0

        event = scheduler.schedule(
            dialogue,
            start,
            start + 3.0,
            emotion,
            event_id
        )

        marker = scene.timeline_markers.new(
            event["reaction"]
        )

        marker.frame = event_id * 90 + 1

        for offset in range(90):

            frame = event_id * 90 + offset + 1

            t = (frame - 1) / FPS

            scene.frame_set(frame)

            # Independent mouth motion for isolation testing.

            apply_mouth(
                mouth,
                width=1.0 + 0.1 * math.sin(t * 4),
                opening=1.0 + 0.2 * math.sin(t * 6)
            )

            assert mouth["controller"].keyframe_insert(
                data_path="scale",
                frame=frame
            )

            before = {
                obj.name: snapshot(obj)
                for obj in protected
            }

            reaction = scheduler.evaluate(event, t)

            result = engine.apply(
                rig,
                face,
                reaction,
                t,
                base_head,
                base_torso
            )

            bpy.context.view_layer.update()

            verify(
                head.rotation_euler,
                tuple(
                    a + b
                    for a, b in zip(
                        base_head,
                        result["head_rotation"]
                    )
                )
            )

            checks["head_checks"] += 1

            verify(
                torso.rotation_euler,
                tuple(
                    a + b
                    for a, b in zip(
                        base_torso,
                        result["torso_rotation"]
                    )
                )
            )

            checks["torso_checks"] += 1

            config = result["facial_config"]

            blink = (
                blink_at(t)
                if profile.enabled("blinking")
                else 1.0
            )

            for index, side in enumerate(
                ("Left", "Right")
            ):

                eye = face["eyes"][side]["controller"]

                brow_data = face["brows"][side]

                brow = brow_data["controller"]

                verify(
                    eye.scale,
                    (1.0, 1.0, max(0.05, config[0] * blink))
                )

                verify(
                    brow.rotation_euler,
                    (0.0, math.radians(config[index + 1]), 0.0)
                )

                location = brow_data["location"].copy()

                location.z += (
                    config[index + 3]
                    * face["lift_scale"]
                )

                verify(brow.location, location)

                checks["facial_checks"] += 3

            for obj in protected:

                verify(
                    snapshot(obj),
                    before[obj.name]
                )

                checks["protected_checks"] += 1

            peak_head = max(
                peak_head,
                max(
                    abs(math.degrees(v))
                    for v in result["head_rotation"]
                )
            )

            peak_torso = max(
                peak_torso,
                max(
                    abs(v)
                    for v in result["torso_degrees"]
                )
            )

            peak_face = max(
                peak_face,
                max(
                    abs(a - b)
                    for a, b in zip(config, NEUTRAL)
                )
            )

            for obj in (head, torso):

                assert obj.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

            insert_face_keyframes(face, frame)

            checks["keyframe_insertions"] += 9

            expected[frame] = {
                obj.name: snapshot(obj)
                for obj in animated + protected
            }

            checks["frame_checks"] += 1

    # Verify stored animation playback.

    for frame, states in expected.items():

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for obj in animated + protected:

            verify(
                snapshot(obj),
                states[obj.name]
            )

            checks["playback_checks"] += 1

    assert peak_head > 0.000001
    assert peak_torso > 0.000001
    assert peak_face > 0.000001

    scene.frame_set(1)

    if character == "college_student_01":

        preview = OUTPUT / "listener_coordination_preview.blend"

        bpy.context.preferences.filepaths.save_version = 0

        bpy.ops.wm.save_as_mainfile(
            filepath=str(preview)
        )

        print("PREVIEW:", preview)

    results.append({
        "character": character,
        "personality": profile.type,
        "maximum_head_rotation": peak_head,
        "maximum_torso_rotation": peak_torso,
        "maximum_facial_change": peak_face,
        "status": "passed"
    })

    print("HEAD ROTATION:", round(peak_head, 4))
    print("TORSO ROTATION:", round(peak_torso, 4))
    print("FACIAL CHANGE:", round(peak_face, 4))
    print("STATUS: PASSED")


summary = {
    "total_characters": len(templates),
    "passed_characters": len(results),
    "fps": FPS,
    "frames_per_character": TOTAL_FRAMES,
    **checks,
    "maximum_error": maximum_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "blender_listener_coordination_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("BLENDER LISTENER COORDINATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE BLENDER LISTENER COORDINATION SUCCESS")
