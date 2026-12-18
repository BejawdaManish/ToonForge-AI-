import bpy
import sys
import math
import json
import time

from pathlib import Path
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from body_controller_engine import build_body_controllers
from personality_engine import load_profile
from personality_pelvis_engine import PersonalityPelvisEngine

started = time.perf_counter()

TOLERANCE = 0.0001

counts = {
    "characters": 0,
    "suites": 0,
    "frame_checks": 0,
    "location_checks": 0,
    "rotation_checks": 0,
    "weight_checks": 0,
    "protected_checks": 0,
    "determinism_checks": 0,
    "movement_checks": 0,
    "neutral_checks": 0
}

maximum_error = 0.0

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

for path in templates:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(scene, "A", path.stem)

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(scene, rig, actor)

    profile = load_profile(path.stem)

    engine = PersonalityPelvisEngine(
        rig, actor, profile
    )

    duplicate = PersonalityPelvisEngine(
        rig, actor, profile
    )

    bpy.context.view_layer.update()

    baseline = {
        obj.name: obj.matrix_world.copy()
        for obj in actor["collection"].objects
    }

    for fps, role, emotion in product(
        (24, 30, 60),
        ("speaker", "listener", "idle"),
        (
            "neutral",
            "happy",
            "angry",
            "confused",
            "surprised",
            "sad"
        )
    ):

        engine.reset()
        duplicate.reset()

        dt = 1.0 / fps
        maximum_movement = 0.0

        for frame in range(fps * 4):

            result = engine.evaluate(
                dt,
                role=role,
                emotion=emotion
            )

            comparison = duplicate.evaluate(
                dt,
                role=role,
                emotion=emotion
            )

            assert result == comparison

            counts["determinism_checks"] += 1

            location = result["location_offset"]
            rotation = result["rotation_offset"]
            weights = result["weight_distribution"]

            for value, limit in zip(
                location,
                engine.calibration["location_limits"]
            ):

                assert math.isfinite(value)
                assert abs(value) <= limit + TOLERANCE

                counts["location_checks"] += 1

            for value, limit in zip(
                rotation,
                engine.calibration["rotation_limits"]
            ):

                assert math.isfinite(value)
                assert abs(value) <= limit + TOLERANCE

                counts["rotation_checks"] += 1

            assert abs(sum(weights) - 1.0) <= TOLERANCE

            assert all(
                0.3 - TOLERANCE <= w <= 0.7 + TOLERANCE
                for w in weights
            )

            counts["weight_checks"] += 3

            maximum_movement = max(
                maximum_movement,
                max(abs(v) for v in location + rotation)
            )

            counts["frame_checks"] += 1

        enabled = (
            profile.enabled("gestures")
            if role == "speaker"
            else profile.enabled("listener_reactions")
            if role == "listener"
            else True
        )

        if enabled and engine.intensity > 0:

            assert maximum_movement > 1e-6

        else:

            assert maximum_movement <= TOLERANCE

        counts["movement_checks"] += 1

        # Verify smooth return to neutral.

        for frame in range(fps * 10):

            result = engine.evaluate(
                dt,
                role="idle",
                strength=0.0
            )

        for value in (
            result["location_offset"]
            + result["rotation_offset"]
        ):

            assert abs(value) <= TOLERANCE

            counts["neutral_checks"] += 1

        bpy.context.view_layer.update()

        # Evaluation must not modify the original rig.

        for obj in actor["collection"].objects:

            before = baseline[obj.name]
            after = obj.matrix_world

            error = max(
                abs(before[r][c] - after[r][c])
                for r in range(4)
                for c in range(4)
            )

            assert error <= TOLERANCE

            maximum_error = max(maximum_error, error)

            counts["protected_checks"] += 1

        counts["suites"] += 1

    counts["characters"] += 1

    print(
        "PASSED:",
        path.stem,
        "PERSONALITY:", profile.type,
        "INTENSITY:", round(engine.intensity, 3)
    )

assert counts["characters"] == 11
assert counts["suites"] == 594

summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key not in ("characters", "suites")
    ),
    "maximum_error": maximum_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

report = output / "personality_pelvis_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL PERSONALITY PELVIS SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PERSONALITY PELVIS SUCCESS")