import bpy
import math
import json
import time

from pathlib import Path

from personality_engine import load_profile
from personality_orientation_engine import (
    PersonalityOrientationEngine
)

ROOT = Path(__file__).resolve().parents[1]

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene


def create_controller(name, parent=None):

    obj = bpy.data.objects.new(name, None)

    scene.collection.objects.link(obj)

    obj.parent = parent
    obj.rotation_mode = "XYZ"

    return obj


root = create_controller("Test_Root")

torso = create_controller("Test_Torso", root)

head = create_controller("Test_Head", torso)

bpy.context.view_layer.update()

rig = {
    "root": root,
    "torso": torso,
    "head": head
}

characters = (
    "athlete_01",
    "businessman_01",
    "college_student_01",
    "developer_01",
    "doctor_01",
    "gamer_01",
    "scientist_01",
    "student_01",
    "tall_student_01",
    "teacher_01",
    "traveller_01"
)

roles = ("speaker", "listener", "idle")

emotions = (
    "neutral",
    "talking",
    "happy",
    "angry",
    "confused",
    "surprised",
    "sad"
)

directions = (
    (0, -1, 0),
    (1, -1, 0),
    (-1, -1, 0),
    (1, 0, 0),
    (-1, 0, 0),
    (0, -1, 1),
    (0, -1, -1)
)

counts = {
    "characters": 0,
    "suites": 0,
    "frame_checks": 0,
    "rotation_checks": 0,
    "speed_checks": 0,
    "deterministic_checks": 0,
    "protected_checks": 0,
    "idle_checks": 0,
    "movement_checks": 0,
    "reset_checks": 0
}

maximum_rotation = 0.0
maximum_speed_ratio = 0.0

personality_types = set()

character_statistics = {}

baseline = {
    obj.name: obj.matrix_world.copy()
    for obj in (root, torso, head)
}

for character in characters:

    profile = load_profile(character)

    personality_types.add(profile.type)

    engine = PersonalityOrientationEngine(
        rig, profile
    )

    duplicate = PersonalityOrientationEngine(
        rig, profile
    )

    character_peak = 0.0

    for fps in (24, 30, 60):

        dt = 1.0 / fps

        for role in roles:

            for emotion in emotions:

                engine.reset()
                duplicate.reset()

                for direction in directions:

                    for frame in range(fps):

                        result = engine.evaluate(
                            direction,
                            dt,
                            role=role,
                            emotion=emotion
                        )

                        repeated = duplicate.evaluate(
                            direction,
                            dt,
                            role=role,
                            emotion=emotion
                        )

                        counts["frame_checks"] += 1

                        assert result == repeated

                        counts["deterministic_checks"] += 1

                        for key in engine.transition.CHANNELS:

                            value = result[key]

                            limit = engine.transition.LIMITS[key]

                            assert math.isfinite(value)

                            assert abs(value) <= limit + 1e-8

                            counts["rotation_checks"] += 1

                            speed = abs(
                                result["velocities"][key]
                            )

                            speed_limit = (
                                engine.transition.SPEEDS[key]
                                * result["motion_speed"]
                            )

                            assert speed <= speed_limit + 1e-8

                            counts["speed_checks"] += 1

                            maximum_speed_ratio = max(
                                maximum_speed_ratio,
                                speed / speed_limit
                            )

                            maximum_rotation = max(
                                maximum_rotation,
                                abs(value)
                            )

                            character_peak = max(
                                character_peak,
                                abs(value)
                            )

                            if role == "idle":

                                assert abs(value) <= 1e-8

                                counts["idle_checks"] += 1

                        for obj in (root, torso, head):

                            error = max(
                                abs(
                                    obj.matrix_world[r][c]
                                    - baseline[obj.name][r][c]
                                )
                                for r in range(4)
                                for c in range(4)
                            )

                            assert error <= 1e-6

                            counts["protected_checks"] += 1

                counts["suites"] += 1

        # Verify movement and return to neutral.

        engine.reset()

        for _ in range(fps * 3):

            result = engine.evaluate(
                (1, -1, 0),
                dt,
                role="listener"
            )

        assert abs(result["head_yaw"]) > 0.1

        assert abs(result["torso_yaw"]) > 0.1

        counts["movement_checks"] += 2

        for _ in range(fps * 6):

            result = engine.evaluate(
                (1, -1, 0),
                dt,
                role="idle"
            )

        for key in engine.transition.CHANNELS:

            assert abs(result[key]) <= 0.01

            counts["idle_checks"] += 1

        engine.reset()

        for value in engine.transition.states.values():

            assert value == 0.0

            counts["reset_checks"] += 1

    character_statistics[character] = {
        "personality": profile.type,
        "maximum_rotation": character_peak,
        "motion_speed": engine.speed
    }

    counts["characters"] += 1

    print(
        "CHARACTER:", character,
        "PERSONALITY:", profile.type,
        "PEAK:", round(character_peak, 4),
        "PASSED"
    )


summary = {
    **counts,

    "personality_types": len(personality_types),

    "total_verified_checks": sum(
        value for key, value in counts.items()
        if key not in ("characters", "suites")
    ),

    "maximum_rotation": maximum_rotation,

    "maximum_speed_ratio": maximum_speed_ratio,

    "character_statistics": character_statistics,

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(parents=True, exist_ok=True)

report = output / "personality_orientation_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("PERSONALITY ORIENTATION VALIDATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE PERSONALITY ORIENTATION SUCCESS")