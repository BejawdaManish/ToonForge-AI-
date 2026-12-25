import bpy
import math
import sys

from pathlib import Path
from mathutils import Vector

sys.path.insert(0, str(Path("engine").resolve()))

from turning_motion_engine import TurningMotionEngine
from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)


FILES = {
    "baseline": Path(
        "outputs/personality_multi_character_movement/"
        "personality_multi_character_movement.blend"
    ),
    "personality": Path(
        "outputs/personality_full_movement/"
        "personality_full_movement.blend"
    )
}

CHARACTERS = {
    "A": ("teacher_01", -90.0),
    "B": ("student_01", 90.0)
}


def normalize(angle):

    return (angle + 180.0) % 360.0 - 180.0


def heading(root):

    forward = root.matrix_world.to_3x3() @ Vector(
        (0.0, -1.0, 0.0)
    )

    return math.degrees(
        math.atan2(forward.x, -forward.y)
    )


def sample(path):

    bpy.ops.wm.open_mainfile(
        filepath=str(path.resolve())
    )

    scene = bpy.context.scene

    roots = {
        aid: bpy.data.objects[
            aid + "__Root_Controller"
        ]
        for aid in CHARACTERS
    }

    values = {
        aid: {} for aid in roots
    }

    scene.frame_set(151)
    bpy.context.view_layer.update()

    initial = {
        aid: heading(root)
        for aid, root in roots.items()
    }

    for frame in range(151, 272):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for aid, root in roots.items():

            values[aid][frame] = normalize(
                heading(root) - initial[aid]
            )

    return values


baseline = sample(FILES["baseline"])
personality = sample(FILES["personality"])

maximum_error = 0.0
checks = 0

for aid, (character, angle) in CHARACTERS.items():

    legacy_engine = TurningMotionEngine(
        start_heading=0.0,
        target_heading=angle,
        duration=4.0,
        direction="left" if angle > 0 else "right"
    )

    personality_engine = TurningMotionEngine(
        start_heading=0.0,
        target_heading=angle,
        duration=4.0,
        direction="left" if angle > 0 else "right",
        personality_motion=PersonalityTurningMotionEngine(
            character
        )
    )

    maximum_difference = 0.0

    for frame in range(151, 272):

        elapsed = (frame - 151) / 30.0

        expected_legacy = legacy_engine.evaluate(
            elapsed
        )["rotation_degrees"]

        expected_personality = personality_engine.evaluate(
            elapsed
        )["rotation_degrees"]

        legacy_error = abs(normalize(
            baseline[aid][frame] - expected_legacy
        ))

        personality_error = abs(normalize(
            personality[aid][frame] - expected_personality
        ))

        maximum_error = max(
            maximum_error,
            legacy_error,
            personality_error
        )

        assert legacy_error <= 0.001, (
            aid, frame, "LEGACY", legacy_error
        )

        assert personality_error <= 0.001, (
            aid, frame, "PERSONALITY", personality_error
        )

        difference = abs(normalize(
            personality[aid][frame]
            - baseline[aid][frame]
        ))

        maximum_difference = max(
            maximum_difference,
            difference
        )

        checks += 2

    if aid == "A":

        assert maximum_difference > 1.0

    else:

        assert maximum_difference <= 0.001

    print("=" * 60)
    print("ACTOR:", aid)
    print("CHARACTER:", character)
    print("BASELINE MIDPOINT:", baseline[aid][211])
    print("PERSONALITY MIDPOINT:", personality[aid][211])
    print("MAXIMUM TIMING DIFFERENCE:", maximum_difference)
    print("BASELINE FINAL:", baseline[aid][271])
    print("PERSONALITY FINAL:", personality[aid][271])
    print("STATUS: PASSED")

print("=" * 60)
print("FINAL PERSONALITY TURNING TIMING SUMMARY")
print("=" * 60)
print("ACTORS: 2")
print("FRAMES PER ACTOR: 121")
print("HEADING CHECKS:", checks)
print("MAXIMUM EXPECTED HEADING ERROR:", maximum_error)
print("PASSED: 2")
print("FAILED: 0")
print("TOONFORGE PERSONALITY TURNING TIMING SUCCESS")
