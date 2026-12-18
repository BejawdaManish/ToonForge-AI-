import bpy
import sys
import math
import json
import time

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from body_controller_engine import build_body_controllers
from body_language_engine import BodyLanguageEngine
from personality_engine import load_profile
from pelvis_overlay_engine import PelvisOverlayEngine

started = time.perf_counter()

FPS = 30
DT = 1.0 / FPS
TOLERANCE = 0.0001

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

counts = {
    "characters": 0,
    "suites": 0,
    "frame_checks": 0,
    "location_checks": 0,
    "rotation_checks": 0,
    "protected_checks": 0,
    "foot_stability_checks": 0,
    "root_stability_checks": 0,
    "geometry_checks": 0,
    "playback_checks": 0,
    "neutral_checks": 0,
    "movement_checks": 0
}

maximum_error = 0.0
maximum_foot_error = 0.0
maximum_playback_error = 0.0


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

for path in templates:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    scene.render.fps = FPS

    actor = load_character(scene, "A", path.stem)

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(scene, rig, actor)

    profile = load_profile(path.stem)

    pelvis = rig["pelvis"]
    root = rig["root"]

    protected = [
        obj
        for obj in actor["collection"].objects
        if obj != pelvis
    ]

    lower_body = [
        obj
        for name, obj in actor["objects"].items()
        if BodyLanguageEngine.classify(name)
        == "lower_body"
    ]

    assert lower_body

    base_location = tuple(pelvis.location)
    base_rotation = tuple(pelvis.rotation_euler)

    for root_yaw in (-90, 0, 90):

        pelvis.animation_data_clear()

        pelvis.location = base_location
        pelvis.rotation_euler = base_rotation

        root.rotation_euler.z = math.radians(root_yaw)

        bpy.context.view_layer.update()

        engine = PelvisOverlayEngine(
            rig, actor, profile
        )

        baseline = {
            obj.name: obj.matrix_basis.copy()
            for obj in protected
        }

        foot_baseline = {
            obj.name: obj.matrix_world.copy()
            for obj in lower_body
        }

        root_baseline = root.matrix_world.copy()

        inverse = root.matrix_world.inverted()

        pelvis_baseline = (
            inverse @ pelvis.matrix_world.translation
        )

        stages = (
            ("speaker", "happy", 1.0, 120),
            ("listener", "confused", 1.0, 120),
            ("speaker", "angry", 1.0, 120),
            ("listener", "sad", 1.0, 120),
            ("idle", "neutral", 1.0, 120),
            ("idle", "neutral", 0.0, 300)
        )

        frame = 0
        expected = {}
        maximum_movement = 0.0

        for role, emotion, strength, duration in stages:

            for index in range(duration):

                frame += 1

                scene.frame_set(frame)

                result = engine.apply(
                    DT,
                    base_location,
                    base_rotation,
                    role=role,
                    emotion=emotion,
                    strength=strength
                )

                actual_offset = (
                    inverse @ pelvis.matrix_world.translation
                ) - pelvis_baseline

                for actual, target, limit in zip(
                    actual_offset,
                    result["location_offset"],
                    engine.engine.calibration["location_limits"]
                ):

                    assert abs(actual - target) <= TOLERANCE
                    assert abs(actual) <= limit + TOLERANCE

                    counts["location_checks"] += 1

                for value, limit in zip(
                    result["rotation_offset"],
                    engine.engine.calibration["rotation_limits"]
                ):

                    assert math.isfinite(value)
                    assert abs(value) <= limit + TOLERANCE

                    counts["rotation_checks"] += 1

                maximum_movement = max(
                    maximum_movement,
                    actual_offset.length
                )

                for obj in protected:

                    error = matrix_error(
                        baseline[obj.name],
                        obj.matrix_basis
                    )

                    assert error <= TOLERANCE

                    maximum_error = max(
                        maximum_error, error
                    )

                    counts["protected_checks"] += 1

                for obj in lower_body:

                    error = matrix_error(
                        foot_baseline[obj.name],
                        obj.matrix_world
                    )

                    assert error <= TOLERANCE

                    maximum_foot_error = max(
                        maximum_foot_error, error
                    )

                    counts["foot_stability_checks"] += 1

                assert matrix_error(
                    root_baseline,
                    root.matrix_world
                ) <= TOLERANCE

                counts["root_stability_checks"] += 1

                for obj in actor["objects"].values():

                    assert all(
                        math.isfinite(value)
                        for row in obj.matrix_world
                        for value in row
                    )

                    counts["geometry_checks"] += 1

                assert pelvis.keyframe_insert(
                    data_path="location",
                    frame=frame
                )

                assert pelvis.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

                expected[frame] = {
                    "location": tuple(pelvis.location),
                    "rotation": tuple(pelvis.rotation_euler)
                }

                counts["frame_checks"] += 1

        assert maximum_movement > 1e-6

        counts["movement_checks"] += 1

        for actual, target in zip(
            tuple(pelvis.location)
            + tuple(pelvis.rotation_euler),
            base_location + base_rotation
        ):

            assert abs(actual - target) <= TOLERANCE

            counts["neutral_checks"] += 1

        # Verify recorded animation playback.

        for current_frame, target in expected.items():

            scene.frame_set(current_frame)
            bpy.context.view_layer.update()

            for actual, wanted in (
                (
                    tuple(pelvis.location),
                    target["location"]
                ),
                (
                    tuple(pelvis.rotation_euler),
                    target["rotation"]
                )
            ):

                error = max(
                    abs(a - b)
                    for a, b in zip(actual, wanted)
                )

                assert error <= TOLERANCE

                maximum_playback_error = max(
                    maximum_playback_error, error
                )

                counts["playback_checks"] += 1

        counts["suites"] += 1

        print(
            "PASSED:",
            path.stem,
            "ROOT YAW:", root_yaw
        )

        if path.stem == "gamer_01" and root_yaw == 0:

            scene.frame_start = 1
            scene.frame_end = frame
            scene.frame_set(1)

            bpy.ops.wm.save_as_mainfile(
                filepath=str(
                    output / "pelvis_overlay_preview.blend"
                )
            )

    counts["characters"] += 1

    print("CHARACTER PASSED:", path.stem)

assert counts["characters"] == 11
assert counts["suites"] == 33

summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key not in ("characters", "suites")
    ),
    "maximum_error": maximum_error,
    "maximum_foot_error": maximum_foot_error,
    "maximum_playback_error": maximum_playback_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

report = output / "pelvis_overlay_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL PELVIS OVERLAY SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PELVIS OVERLAY SUCCESS")