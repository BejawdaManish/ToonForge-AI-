import bpy
import sys
import math
import json
import time

from pathlib import Path
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from body_controller_engine import build_body_controllers
from body_language_engine import BodyLanguageEngine
from personality_engine import load_profile
from idle_overlay_engine import IdleOverlayEngine

started = time.perf_counter()

TOLERANCE = 0.0001
FPS = 30
DT = 1.0 / FPS

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

counts = {
    "characters": 0,
    "suites": 0,
    "frame_checks": 0,
    "breathing_checks": 0,
    "rotation_checks": 0,
    "protected_checks": 0,
    "foot_stability_checks": 0,
    "root_stability_checks": 0,
    "pelvis_stability_checks": 0,
    "geometry_checks": 0,
    "keyframe_checks": 0,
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


def vector_error(a, b):

    return max(
        abs(x - y)
        for x, y in zip(a, b)
    )


templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

stages = (
    ("idle", 1.0, 150),
    ("speaker", 1.0, 120),
    ("listener", 1.0, 120),
    ("idle", 1.0, 150),
    ("idle", 0.0, 360)
)

total_frames = sum(
    frames for _, _, frames in stages
)


for path in templates:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = total_frames

    actor = load_character(
        scene, "A", path.stem
    )

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(scene, rig, actor)

    profile = load_profile(path.stem)

    root = rig["root"]
    pelvis = rig["pelvis"]
    torso = rig["torso"]

    bpy.context.view_layer.update()

    engine = IdleOverlayEngine(
        rig, actor, profile
    )

    animated = [
        torso,
        engine.shoulders["Left"],
        engine.shoulders["Right"]
    ]

    original = engine.capture_baseline()

    protected = [
        obj
        for obj in actor["collection"].objects
        if obj not in animated
    ]

    feet = [
        obj
        for name, obj in actor["objects"].items()
        if BodyLanguageEngine.classify(name)
        == "lower_body"
    ]

    assert feet

    for yaw in (-90, 0, 90):

        for obj in animated:

            obj.animation_data_clear()

        root.rotation_euler.z = math.radians(yaw)

        torso.location = original["torso_location"]
        torso.rotation_euler = original["torso_rotation"]

        engine.shoulders["Left"].rotation_euler = (
            original["left_shoulder_rotation"]
        )

        engine.shoulders["Right"].rotation_euler = (
            original["right_shoulder_rotation"]
        )

        scene.frame_set(1)

        bpy.context.view_layer.update()

        engine.reset()

        baseline = engine.capture_baseline()

        root_before = root.matrix_world.copy()
        pelvis_before = pelvis.matrix_world.copy()

        torso_before = (
            root.matrix_world.inverted()
            @ torso.matrix_world.translation
        )

        protected_before = {
            obj.name: obj.matrix_basis.copy()
            for obj in protected
        }

        feet_before = {
            obj.name: obj.matrix_world.copy()
            for obj in feet
        }

        expected = {}

        frame = 0
        changed_frames = 0

        for role, strength, duration in stages:

            for _ in range(duration):

                frame += 1

                scene.frame_set(frame)

                bpy.context.view_layer.update()

                result = engine.apply(
                    DT,
                    baseline,
                    role=role,
                    strength=strength
                )

                # Verify actual breathing displacement.

                torso_position = (
                    root.matrix_world.inverted()
                    @ torso.matrix_world.translation
                )

                displacement = (
                    torso_position - torso_before
                )

                target = Vector((
                    0.0,
                    0.0,
                    result["adaptive_breathing_offset"]
                ))

                error = vector_error(
                    displacement, target
                )

                assert error <= TOLERANCE

                assert abs(displacement.z) <= (
                    engine.calibration["breathing_limit"]
                    + TOLERANCE
                )

                counts["breathing_checks"] += 1

                # Verify actual additive rotations.

                for obj, base_key, offset_key, limit_key in (
                    (
                        torso,
                        "torso_rotation",
                        "torso_rotation_offset",
                        "torso_rotation_limits"
                    ),
                    (
                        engine.shoulders["Left"],
                        "left_shoulder_rotation",
                        "left_shoulder_offset",
                        "shoulder_rotation_limits"
                    ),
                    (
                        engine.shoulders["Right"],
                        "right_shoulder_rotation",
                        "right_shoulder_offset",
                        "shoulder_rotation_limits"
                    )
                ):

                    base = Euler(
                        baseline[base_key], "XYZ"
                    ).to_quaternion()

                    actual = (
                        base.inverted()
                        @ obj.rotation_euler.to_quaternion()
                    ).to_euler("XYZ")

                    for value, wanted, limit in zip(
                        actual,
                        result[offset_key],
                        engine.calibration[limit_key]
                    ):

                        assert math.isfinite(value)

                        assert abs(
                            value - wanted
                        ) <= TOLERANCE

                        assert abs(value) <= (
                            limit + TOLERANCE
                        )

                        counts["rotation_checks"] += 1

                if (
                    abs(displacement.z) > 1e-6
                    or any(
                        abs(v) > 1e-6
                        for v in result["torso_rotation_offset"]
                    )
                ):

                    changed_frames += 1

                for obj in protected:

                    error = matrix_error(
                        protected_before[obj.name],
                        obj.matrix_basis
                    )

                    assert error <= TOLERANCE

                    maximum_error = max(
                        maximum_error, error
                    )

                    counts["protected_checks"] += 1

                for obj in feet:

                    error = matrix_error(
                        feet_before[obj.name],
                        obj.matrix_world
                    )

                    assert error <= TOLERANCE

                    maximum_foot_error = max(
                        maximum_foot_error, error
                    )

                    counts["foot_stability_checks"] += 1

                assert matrix_error(
                    root_before, root.matrix_world
                ) <= TOLERANCE

                counts["root_stability_checks"] += 1

                assert matrix_error(
                    pelvis_before, pelvis.matrix_world
                ) <= TOLERANCE

                counts["pelvis_stability_checks"] += 1

                for obj in actor["objects"].values():

                    assert all(
                        math.isfinite(value)
                        for row in obj.matrix_world
                        for value in row
                    )

                    counts["geometry_checks"] += 1

                # Insert animation keyframes.

                expected[frame] = engine.capture_baseline()

                assert torso.keyframe_insert(
                    data_path="location",
                    frame=frame
                )

                counts["keyframe_checks"] += 1

                for obj in animated:

                    assert obj.keyframe_insert(
                        data_path="rotation_euler",
                        frame=frame
                    )

                    counts["keyframe_checks"] += 1

                counts["frame_checks"] += 1

        assert changed_frames > 0

        counts["movement_checks"] += 1

        # Verify neutral release.

        final = engine.capture_baseline()

        for key in baseline:

            assert vector_error(
                final[key], baseline[key]
            ) <= TOLERANCE

            counts["neutral_checks"] += 1

        # Verify animation playback.

        for frame in range(1, total_frames + 1):

            scene.frame_set(frame)

            bpy.context.view_layer.update()

            actual = engine.capture_baseline()

            for key, target in expected[frame].items():

                error = vector_error(
                    actual[key], target
                )

                assert error <= TOLERANCE

                maximum_playback_error = max(
                    maximum_playback_error, error
                )

                counts["playback_checks"] += 1

        counts["suites"] += 1

        print(
            "PASSED:", path.stem,
            "| YAW:", yaw,
            "| FRAMES:", total_frames,
            "| CHANGED:", changed_frames
        )

        if path.stem == "gamer_01" and yaw == 0:

            scene.frame_set(1)

            bpy.ops.wm.save_as_mainfile(
                filepath=str(
                    output / "idle_overlay_preview.blend"
                )
            )

    counts["characters"] += 1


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

report = output / "idle_overlay_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL IDLE OVERLAY REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE IDLE OVERLAY REGRESSION SUCCESS")