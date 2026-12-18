import bpy
import math
import json
import time

from pathlib import Path
from mathutils import Vector

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from body_controller_engine import build_body_controllers
from personality_engine import load_profile
from orientation_overlay_engine import OrientationOverlayEngine


ROOT = Path(__file__).resolve().parents[1]

TOLERANCE = 0.0001

started = time.perf_counter()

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
    "frame_checks": 0,
    "rotation_checks": 0,
    "geometry_checks": 0,
    "protected_checks": 0,
    "ownership_checks": 0,
    "direction_checks": 0,
    "neutral_checks": 0
}

statistics = {}

maximum_error = 0.0


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def angle(a, b):

    return math.degrees(
        a.normalized().angle(b.normalized())
    )


for character in characters:

    bpy.ops.wm.read_factory_settings(
        use_empty=True
    )

    scene = bpy.context.scene

    actor = load_character(
        scene,
        "A",
        character
    )

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(
        scene,
        rig,
        actor
    )

    profile = load_profile(character)

    engine = OrientationOverlayEngine(
        rig,
        profile
    )

    assert len(actor["controllers"]) == 16

    head = rig["head"]
    torso = rig["torso"]
    root = rig["root"]

    protected = [
        obj
        for obj in actor["collection"].objects
        if obj not in (head, torso)
    ]

    character_frames = 0

    maximum_rotation = 0.0

    for root_yaw in (-90, 0, 90):

        root.rotation_euler.z = (
            math.radians(root_yaw)
        )

        head.rotation_euler = (0, 0, 0)
        torso.rotation_euler = (0, 0, 0)

        bpy.context.view_layer.update()

        rotation = (
            root.matrix_world.to_quaternion()
        )

        forward = rotation @ Vector((0, -1, 0))

        local_baseline = {
            obj.name: obj.matrix_basis.copy()
            for obj in protected
        }

        for direction in directions:

            engine.reset()

            head.rotation_euler = (0, 0, 0)
            torso.rotation_euler = (0, 0, 0)

            bpy.context.view_layer.update()

            world_direction = (
                rotation @ Vector(direction)
            ).normalized()

            initial_forward = (
                head.matrix_world.to_quaternion()
                @ Vector((0, -1, 0))
            )

            initial_angle = angle(
                initial_forward,
                world_direction
            )

            for frame in range(120):

                result = engine.apply(
                    world_direction,
                    1.0 / 30.0,
                    (0, 0, 0),
                    (0, 0, 0),
                    role="listener",
                    emotion="neutral"
                )

                counts["frame_checks"] += 1

                character_frames += 1

                for key, limits in (
                    ("head", engine.HEAD_LIMITS),
                    ("torso", engine.TORSO_LIMITS)
                ):

                    for axis in range(3):

                        value = math.degrees(
                            rig[key].rotation_euler[axis]
                        )

                        assert math.isfinite(value)

                        assert abs(value) <= (
                            limits[axis] + TOLERANCE
                        )

                        maximum_rotation = max(
                            maximum_rotation,
                            abs(value)
                        )

                        counts["rotation_checks"] += 1

                for obj in protected:

                    error = matrix_error(
                        obj.matrix_basis,
                        local_baseline[obj.name]
                    )

                    assert error <= TOLERANCE, (
                        character,
                        obj.name,
                        error
                    )

                    maximum_error = max(
                        maximum_error,
                        error
                    )

                    counts["protected_checks"] += 1

                for obj in actor["objects"].values():

                    assert all(
                        math.isfinite(value)
                        for row in obj.matrix_world
                        for value in row
                    )

                    counts["geometry_checks"] += 1

                    assert obj.get("actor_id") == "A"

                    counts["ownership_checks"] += 1

            # Verify that the actual head turns
            # toward the intended world-space target.

            actual_forward = (
                head.matrix_world.to_quaternion()
                @ Vector((0, -1, 0))
            )

            final_angle = angle(
                actual_forward,
                world_direction
            )

            if initial_angle > 1.0:

                assert final_angle < initial_angle, (
                    character,
                    root_yaw,
                    direction,
                    initial_angle,
                    final_angle
                )

            else:

                assert final_angle <= 0.1

            counts["direction_checks"] += 1

            # Verify smooth return to neutral.

            for frame in range(240):

                result = engine.apply(
                    forward,
                    1.0 / 30.0,
                    (0, 0, 0),
                    (0, 0, 0),
                    role="idle"
                )

            for key in ("head", "torso"):

                for value in rig[key].rotation_euler:

                    assert abs(value) <= TOLERANCE

                    counts["neutral_checks"] += 1

    counts["characters"] += 1

    statistics[character] = {
        "personality": profile.type,
        "frame_checks": character_frames,
        "maximum_rotation": maximum_rotation,
        "controllers": len(actor["controllers"]),
        "geometry_objects": len(actor["objects"]),
        "status": "PASSED"
    }

    print("=" * 60)
    print("CHARACTER:", character)
    print("PERSONALITY:", profile.type)
    print("FRAME CHECKS:", character_frames)
    print("MAXIMUM ROTATION:", maximum_rotation)
    print("ORIENTATION: PASSED")


summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key != "characters"
    ),
    "maximum_error": maximum_error,
    "character_statistics": statistics,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(
    parents=True,
    exist_ok=True
)

report = output / "universal_orientation_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL CHARACTER ORIENTATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    if key != "character_statistics":

        print(key.upper(), ":", value)

print("REPORT:", report)

print(
    "TOONFORGE UNIVERSAL CHARACTER ORIENTATION SUCCESS"
)