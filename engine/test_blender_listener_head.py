import bpy
import sys
import json
import time
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from personality_engine import load_profile

from listener_reaction_scheduler import (
    ListenerReactionScheduler
)

from listener_head_animation_engine import (
    ListenerHeadAnimationEngine
)

OUTPUT = ROOT / "outputs/listener_reactions"

OUTPUT.mkdir(parents=True, exist_ok=True)

TEMPLATES = ROOT / "assets/characters/templates"

FPS = 30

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

FRAMES_PER_EVENT = 90

TOTAL_FRAMES = len(CASES) * FRAMES_PER_EVENT

TOLERANCE = 0.0001

started = time.perf_counter()

frame_checks = 0
playback_checks = 0
protected_checks = 0
movement_checks = 0
keyframes = 0

maximum_playback_error = 0.0
maximum_protected_error = 0.0

results = []


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


templates = sorted(TEMPLATES.glob("*.blend"))

assert len(templates) == 11, (
    "Expected 11 character templates",
    len(templates)
)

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

    head = rig["head"]
    root = rig["root"]

    profile = load_profile(character)

    scheduler = ListenerReactionScheduler(profile)

    engine = ListenerHeadAnimationEngine(profile)

    base_rotation = tuple(head.rotation_euler)

    bpy.context.view_layer.update()

    protected = [
        root,
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values()
    ]

    baseline = {
        obj.name: obj.matrix_world.copy()
        for obj in protected
    }

    expected = {}

    character_peak = 0.0

    for event_id, (dialogue, emotion) in enumerate(CASES):

        start = event_id * 3.0
        end = start + 3.0

        event = scheduler.schedule(
            dialogue,
            start,
            end,
            emotion,
            event_id
        )

        marker = scene.timeline_markers.new(
            event["reaction"]
        )

        marker.frame = event_id * FRAMES_PER_EVENT + 1

        event_peak = 0.0

        for offset in range(FRAMES_PER_EVENT):

            frame = (
                event_id * FRAMES_PER_EVENT
                + offset + 1
            )

            t = (frame - 1) / FPS

            scene.frame_set(frame)

            reaction = scheduler.evaluate(
                event,
                t
            )

            result = engine.apply(
                head,
                reaction,
                base_rotation
            )

            bpy.context.view_layer.update()

            actual = tuple(head.rotation_euler)

            target = tuple(
                base + delta
                for base, delta in zip(
                    base_rotation,
                    result["rotation_radians"]
                )
            )

            error = max(
                abs(a - b)
                for a, b in zip(actual, target)
            )

            assert error <= TOLERANCE

            expected[frame] = target

            frame_checks += 1

            magnitude = max(
                abs(v)
                for v in result["rotation_degrees"]
            )

            event_peak = max(
                event_peak,
                magnitude
            )

            character_peak = max(
                character_peak,
                magnitude
            )

            for obj in protected:

                error = matrix_error(
                    baseline[obj.name],
                    obj.matrix_world
                )

                maximum_protected_error = max(
                    maximum_protected_error,
                    error
                )

                assert error <= TOLERANCE, obj.name

                protected_checks += 1

            head.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            keyframes += 1

        if (
            event["scheduled"]
            and event["head_strength"] > 0
        ):

            assert event_peak > 1e-6

            movement_checks += 1

    # Verify stored animation during playback.

    for frame, target in expected.items():

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        actual = tuple(head.rotation_euler)

        error = max(
            abs(a - b)
            for a, b in zip(actual, target)
        )

        maximum_playback_error = max(
            maximum_playback_error,
            error
        )

        assert error <= TOLERANCE

        playback_checks += 1

        for obj in protected:

            error = matrix_error(
                baseline[obj.name],
                obj.matrix_world
            )

            maximum_protected_error = max(
                maximum_protected_error,
                error
            )

            assert error <= TOLERANCE

            protected_checks += 1

    scene.frame_set(1)

    if character == "college_student_01":

        preview = (
            OUTPUT / "listener_head_preview.blend"
        )

        bpy.ops.wm.save_as_mainfile(
            filepath=str(preview)
        )

        print("PREVIEW:", preview)

    results.append({
        "character": character,
        "personality": profile.type,
        "frames": TOTAL_FRAMES,
        "maximum_rotation": character_peak,
        "status": "passed"
    })

    print("MAX ROTATION:", character_peak)
    print("STATUS: PASSED")


summary = {
    "total_characters": len(templates),
    "passed_characters": len(results),
    "fps": FPS,
    "events_per_character": len(CASES),
    "frames_per_character": TOTAL_FRAMES,
    "frame_checks": frame_checks,
    "playback_checks": playback_checks,
    "protected_checks": protected_checks,
    "movement_checks": movement_checks,
    "keyframes": keyframes,
    "maximum_playback_error": maximum_playback_error,
    "maximum_protected_error": maximum_protected_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "blender_listener_head_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("BLENDER LISTENER HEAD ANIMATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE BLENDER LISTENER HEAD SUCCESS")