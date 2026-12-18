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
from personality_engine import load_profile
from orientation_overlay_engine import OrientationOverlayEngine

started = time.perf_counter()

FPS = 30
DT = 1.0 / FPS
TOLERANCE = 0.0001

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

output = ROOT / "outputs/body_orientation"
output.mkdir(parents=True, exist_ok=True)

counts = {
    "characters": 0,
    "suites": 0,
    "frame_checks": 0,
    "rotation_checks": 0,
    "speed_checks": 0,
    "rear_stability_checks": 0,
    "protected_checks": 0,
    "geometry_checks": 0,
    "playback_checks": 0,
    "release_checks": 0,
    "neutral_checks": 0
}

maximum_speed_ratio = 0.0
maximum_playback_error = 0.0


def matrix_error(a, b):
    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def direction_from_yaw(yaw):
    radians = math.radians(yaw)

    return Vector((
        math.sin(radians),
        -math.cos(radians),
        0.0
    ))


for character in characters:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    scene.render.fps = FPS

    actor = load_character(scene, "A", character)

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(scene, rig, actor)

    profile = load_profile(character)

    engine = OrientationOverlayEngine(rig, profile)

    assert len(actor["controllers"]) == 16

    head = rig["head"]
    torso = rig["torso"]
    root = rig["root"]

    protected = [
        obj for obj in actor["collection"].objects
        if obj not in (head, torso)
    ]

    for root_yaw in (-90, 0, 90):

        for side in (-1, 1):

            head.animation_data_clear()
            torso.animation_data_clear()

            root.rotation_euler.z = math.radians(root_yaw)

            head.rotation_euler = (0, 0, 0)
            torso.rotation_euler = (0, 0, 0)

            engine.reset()

            bpy.context.view_layer.update()

            rotation = root.matrix_world.to_quaternion()

            baseline = {
                obj.name: obj.matrix_basis.copy()
                for obj in protected
            }

            sequence = []

            # Approach the rear boundary.
            sequence.extend(
                (side * yaw, "approach")
                for yaw in range(171)
            )

            # Hold the rear-facing target.
            sequence.extend(
                (side * 170, "rear")
                for _ in range(90)
            )

            # Repeatedly cross the 180-degree boundary.
            for cycle in range(5):

                sequence.extend(
                    (side * yaw, "rear")
                    for yaw in range(170, 191)
                )

                sequence.extend(
                    (side * yaw, "rear")
                    for yaw in range(190, 169, -1)
                )

            # Leave the rear-lock region.
            sequence.extend(
                (side * yaw, "release")
                for yaw in range(170, 221)
            )

            sequence.extend(
                (side * 220, "release")
                for _ in range(300)
            )

            # Return to neutral.
            sequence.extend(
                (0, "idle")
                for _ in range(300)
            )

            previous = {
                "head": (0.0, 0.0, 0.0),
                "torso": (0.0, 0.0, 0.0)
            }

            expected = {}

            for frame, (yaw, stage) in enumerate(
                sequence, start=1
            ):

                scene.frame_set(frame)

                world_direction = (
                    rotation @ direction_from_yaw(yaw)
                ).normalized()

                role = (
                    "idle" if stage == "idle"
                    else "listener"
                )

                result = engine.apply(
                    world_direction,
                    DT,
                    (0, 0, 0),
                    (0, 0, 0),
                    role=role,
                    emotion="neutral"
                )

                expected[frame] = {}

                for key, limits, speeds in (
                    (
                        "head",
                        engine.HEAD_LIMITS,
                        (60.0, 0.0, 90.0)
                    ),
                    (
                        "torso",
                        engine.TORSO_LIMITS,
                        (25.0, 0.0, 45.0)
                    )
                ):

                    current = tuple(
                        rig[key].rotation_euler
                    )

                    for axis in range(3):

                        value = math.degrees(
                            current[axis]
                        )

                        assert math.isfinite(value)

                        assert abs(value) <= (
                            limits[axis] + TOLERANCE
                        )

                        counts["rotation_checks"] += 1

                        speed = abs(math.degrees(
                            current[axis]
                            - previous[key][axis]
                        )) / DT

                        limit = (
                            speeds[axis]
                            * result["motion_speed"]
                        )

                        assert speed <= limit + 0.001, (
                            character,
                            frame,
                            key,
                            axis,
                            speed,
                            limit
                        )

                        if limit > 0:

                            maximum_speed_ratio = max(
                                maximum_speed_ratio,
                                speed / limit
                            )

                        counts["speed_checks"] += 1

                    previous[key] = current

                    expected[frame][key] = current

                    rig[key].keyframe_insert(
                        data_path="rotation_euler",
                        frame=frame
                    )

                if stage == "rear":

                    assert side * head.rotation_euler.z > 0

                    assert side * torso.rotation_euler.z > 0

                    counts["rear_stability_checks"] += 2

                for obj in protected:

                    error = matrix_error(
                        obj.matrix_basis,
                        baseline[obj.name]
                    )

                    assert error <= TOLERANCE

                    counts["protected_checks"] += 1

                for obj in actor["objects"].values():

                    assert all(
                        math.isfinite(value)
                        for row in obj.matrix_world
                        for value in row
                    )

                    counts["geometry_checks"] += 1

                counts["frame_checks"] += 1

            release_frame = len(sequence) - 300

            for key in ("head", "torso"):

                assert (
                    side * expected[release_frame][key][2]
                    < -math.radians(1.0)
                )

                counts["release_checks"] += 1

                for value in rig[key].rotation_euler:

                    assert abs(value) <= TOLERANCE

                    counts["neutral_checks"] += 1

            # Verify saved animation keyframes.
            for frame, rotations in expected.items():

                scene.frame_set(frame)

                bpy.context.view_layer.update()

                for key in ("head", "torso"):

                    actual = tuple(
                        rig[key].rotation_euler
                    )

                    error = max(
                        abs(a - b)
                        for a, b in zip(
                            actual,
                            rotations[key]
                        )
                    )

                    assert error <= TOLERANCE

                    maximum_playback_error = max(
                        maximum_playback_error,
                        error
                    )

                    counts["playback_checks"] += 1

            counts["suites"] += 1

            print(
                "PASSED:",
                character,
                "ROOT:", root_yaw,
                "SIDE:", side
            )

            if (
                character == "gamer_01"
                and root_yaw == 0
                and side == 1
            ):

                scene.frame_start = 1
                scene.frame_end = len(sequence)
                scene.frame_set(1)

                bpy.ops.wm.save_as_mainfile(
                    filepath=str(
                        output / "rear_orientation_preview.blend"
                    )
                )

    counts["characters"] += 1

    print("CHARACTER PASSED:", character)


assert counts["characters"] == 11
assert counts["suites"] == 66

summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key not in ("characters", "suites")
    ),
    "maximum_speed_ratio": maximum_speed_ratio,
    "maximum_playback_error": maximum_playback_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started,
        4
    )
}

report = output / "rear_orientation_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL REAR ORIENTATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE REAR ORIENTATION SUCCESS")