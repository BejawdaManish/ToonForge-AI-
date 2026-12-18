import bpy
import math
import json
import time

from pathlib import Path
from mathutils import Vector

from personality_engine import load_profile
from orientation_overlay_engine import OrientationOverlayEngine


ROOT = Path(__file__).resolve().parents[1]

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene


def create_controller(name, location, parent=None):

    obj = bpy.data.objects.new(name, None)

    scene.collection.objects.link(obj)

    obj.parent = parent
    obj.location = location
    obj.rotation_mode = "XYZ"

    return obj


root = create_controller(
    "Root", (0, 0, 0)
)

pelvis = create_controller(
    "Pelvis", (0, 0, 1), root
)

torso = create_controller(
    "Torso", (0, 0, 0.5), pelvis
)

head = create_controller(
    "Head", (0, 0, 1), torso
)

arm = create_controller(
    "Arm", (0.5, 0, 0.5), torso
)

eye = create_controller(
    "Eye", (0.2, -0.3, 0.2), head
)

mouth = create_controller(
    "Mouth", (0, -0.3, -0.2), head
)

leg = create_controller(
    "Leg", (0.2, 0, 0.5), root
)

rig = {
    "root": root,
    "head": head,
    "torso": torso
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

protected = (
    root, pelvis, arm, eye, mouth, leg
)

counts = {
    "characters": 0,
    "frame_checks": 0,
    "rotation_checks": 0,
    "protected_local_checks": 0,
    "protected_world_checks": 0,
    "application_checks": 0,
    "neutral_checks": 0,
    "movement_checks": 0,
    "baseline_checks": 0
}

maximum_error = 0.0


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


for character in characters:

    profile = load_profile(character)

    engine = OrientationOverlayEngine(
        rig, profile
    )

    for fps in (24, 30, 60):

        engine.reset()

        dt = 1.0 / fps

        moved = False

        for frame in range(fps * 8):

            t = frame / fps

            base_head = (
                math.radians(5 * math.sin(t * 2)),
                math.radians(3 * math.cos(t)),
                math.radians(4 * math.sin(t))
            )

            base_torso = (
                math.radians(2 * math.sin(t)),
                math.radians(2 * math.cos(t)),
                math.radians(3 * math.sin(t))
            )

            head.rotation_euler = base_head
            torso.rotation_euler = base_torso

            arm.rotation_euler.x = (
                0.2 * math.sin(t)
            )

            eye.scale.z = (
                0.8 + 0.2 * math.cos(t)
            )

            mouth.scale.z = (
                0.5 + 0.4 * math.sin(t)
            )

            bpy.context.view_layer.update()

            local_baseline = {
                obj.name: obj.matrix_basis.copy()
                for obj in protected
            }

            world_baseline = {
                obj.name: obj.matrix_world.copy()
                for obj in (root, pelvis, leg)
            }

            if t < 2:

                direction = (1, -1, 0)
                role = "listener"

            elif t < 4:

                direction = (-1, -1, 0)
                role = "speaker"

            elif t < 6:

                direction = (0, -1, 1)
                role = "listener"

            else:

                direction = (0, -1, 0)
                role = "idle"

            result = engine.apply(
                direction,
                dt,
                base_head,
                base_torso,
                role=role
            )

            counts["frame_checks"] += 1

            for obj, key, limits in (
                (
                    head,
                    "head_rotation",
                    engine.HEAD_LIMITS
                ),
                (
                    torso,
                    "torso_rotation",
                    engine.TORSO_LIMITS
                )
            ):

                for axis in range(3):

                    actual = obj.rotation_euler[axis]

                    expected = result[key][axis]

                    error = abs(actual - expected)

                    assert error <= 1e-6

                    maximum_error = max(
                        maximum_error, error
                    )

                    counts["application_checks"] += 1

                    assert abs(actual) <= (
                        math.radians(limits[axis])
                        + 1e-6
                    )

                    counts["rotation_checks"] += 1

            for obj in protected:

                error = matrix_error(
                    obj.matrix_basis,
                    local_baseline[obj.name]
                )

                assert error <= 1e-6

                counts["protected_local_checks"] += 1

            for obj in (root, pelvis, leg):

                error = matrix_error(
                    obj.matrix_world,
                    world_baseline[obj.name]
                )

                assert error <= 1e-6

                counts["protected_world_checks"] += 1

            if any(
                abs(v) > 0.01
                for v in result["head_offset"]
            ):

                moved = True

        assert moved

        counts["movement_checks"] += 1

        # Verify gradual return to baseline.

        for _ in range(fps * 6):

            result = engine.apply(
                (0, -1, 0),
                dt,
                base_head,
                base_torso,
                role="idle"
            )

        for key in ("head_offset", "torso_offset"):

            for value in result[key]:

                assert abs(value) <= 0.0002

                counts["neutral_checks"] += 1

        # Verify preservation of existing poses
        # outside the provisional orientation limits.

        base = (0.0, 0.0, math.radians(50))

        offset = (0.0, 0.0, math.radians(10))

        blended = engine.blend(
            base,
            offset,
            engine.HEAD_LIMITS
        )

        assert blended == base

        counts["baseline_checks"] += 1

    counts["characters"] += 1

    print("CHARACTER:", character, "PASSED")


summary = {
    **counts,

    "total_verified_checks": sum(
        value for key, value in counts.items()
        if key != "characters"
    ),

    "maximum_application_error": maximum_error,

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(parents=True, exist_ok=True)

report = output / "orientation_overlay_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("ORIENTATION OVERLAY VALIDATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE ORIENTATION OVERLAY SUCCESS")