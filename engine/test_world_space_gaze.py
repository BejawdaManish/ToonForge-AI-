
import bpy
import sys
import math
import json

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    apply_expression,
    NEUTRAL
)

from gaze_controller_engine import (
    GazeControllerEngine,
    matrix_error
)

from world_space_gaze_engine import (
    WorldSpaceGazeEngine
)

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/gaze"

TOLERANCE = 0.0001


def test_character(path):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(1)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    apply_expression(face, NEUTRAL)

    gaze = GazeControllerEngine(
        scene, rig, face
    )

    tracker = WorldSpaceGazeEngine(gaze)

    moving = [
        obj
        for objects in gaze.components.values()
        for obj in objects
    ]

    protected = [
        obj for obj in rig["objects"]
        if obj not in moving
    ]

    bpy.context.view_layer.update()

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
    }

    center = sum(
        (
            ctrl.matrix_world.translation
            for ctrl in gaze.controls.values()
        ),
        Vector((0, 0, 0))
    ) / 2

    orientation = (
        rig["head"].matrix_world.to_quaternion()
    )

    targets = {
        "center": (0, -5, 0),
        "left": (-0.5, -5, 0),
        "right": (0.5, -5, 0),
        "up": (0, -5, 0.5),
        "down": (0, -5, -0.5),
        "upper_left": (-0.5, -5, 0.5),
        "lower_right": (0.5, -5, -0.5),
        "extreme_right": (5, -1, 0),
        "extreme_up": (0, -1, 5),
        "behind": (0, 5, 0)
    }

    results = {}

    protected_checks = 0
    limit_checks = 0

    for name, offset in targets.items():

        target = center + (
            orientation @ Vector(offset)
        )

        state = tracker.apply(target)

        results[name] = state

        for side, eye in state.items():

            assert abs(eye["yaw"]) <= 12.0
            assert abs(eye["pitch"]) <= 8.0

            limit_checks += 2

            if name == "behind":

                assert not eye["valid"]

            else:

                assert eye["valid"]

            if name == "left":

                assert eye["yaw"] < 0

            if name == "right":

                assert eye["yaw"] > 0

            if name == "up":

                assert eye["pitch"] > 0

            if name == "down":

                assert eye["pitch"] < 0

            if name.startswith("extreme"):

                assert eye["limited"]

            ctrl = gaze.controls[side]

            assert abs(
                math.degrees(ctrl.rotation_euler.z)
                - eye["yaw"]
            ) < TOLERANCE

            assert abs(
                math.degrees(ctrl.rotation_euler.x)
                + eye["pitch"]
            ) < TOLERANCE

        for obj in protected:

            assert matrix_error(
                obj.matrix_world,
                original[obj.name]
            ) <= TOLERANCE

            protected_checks += 1

    # Both eyes converge toward a common target.

    neutral = results["center"]

    assert neutral["Left"]["yaw"] > 0
    assert neutral["Right"]["yaw"] < 0

    # Coincident target handling.

    origin = gaze.controls[
        "Left"
    ].matrix_world.translation.copy()

    invalid = tracker.evaluate_eye(
        "Left", origin
    )

    assert not invalid["valid"]

    # Verify tracking with a rotated head.

    tracker.reset()

    head = rig["head"]

    original_rotation = head.rotation_euler.copy()

    head.rotation_euler.z += math.radians(25)

    bpy.context.view_layer.update()

    rotated_center = sum(
        (
            ctrl.matrix_world.translation
            for ctrl in gaze.controls.values()
        ),
        Vector((0, 0, 0))
    ) / 2

    rotated_orientation = (
        head.matrix_world.to_quaternion()
    )

    target = rotated_center + (
        rotated_orientation
        @ Vector((0, -5, 0))
    )

    rotated = tracker.apply(target)

    for side in gaze.SIDES:

        assert rotated[side]["valid"]

        assert abs(
            rotated[side]["yaw"]
            - neutral[side]["yaw"]
        ) < 0.01

        assert abs(
            rotated[side]["pitch"]
            - neutral[side]["pitch"]
        ) < 0.01

    tracker.reset()

    head.rotation_euler = original_rotation

    bpy.context.view_layer.update()

    restoration_error = max(
        matrix_error(
            obj.matrix_world,
            original[obj.name]
        )
        for obj in rig["objects"]
    )

    assert restoration_error <= TOLERANCE

    print("CHARACTER:", path.stem)
    print("TARGET TESTS:", len(targets))
    print("BINOCULAR CONVERGENCE: PASSED")
    print("ROTATED HEAD TRACKING: PASSED")
    print("INVALID TARGET HANDLING: PASSED")
    print("ROTATION LIMITS: PASSED")
    print("PROTECTED GEOMETRY: PASSED")
    print("RESTORATION ERROR:", restoration_error)
    print("WORLD SPACE GAZE: PASSED")

    return {
        "character": path.stem,
        "targets": len(targets),
        "eye_evaluations": len(targets) * 2,
        "limit_checks": limit_checks,
        "protected_checks": protected_checks,
        "restoration_error": restoration_error,
        "results": results
    }


def main():

    OUTPUT.mkdir(
        parents=True, exist_ok=True
    )

    paths = sorted(ASSETS.glob("*.blend"))

    assert paths, "No character templates"

    results = []
    failures = []

    for path in paths:

        print("\n" + "=" * 60)

        try:

            results.append(
                test_character(path)
            )

        except Exception as error:

            failures.append({
                "character": path.stem,
                "error": str(error)
            })

            print("FAILED:", path.stem, repr(error))

    summary = {
        "characters": len(paths),
        "passed": len(results),
        "failed": len(failures),
        "target_tests": sum(
            r["targets"] for r in results
        ),
        "eye_evaluations": sum(
            r["eye_evaluations"] for r in results
        ),
        "limit_checks": sum(
            r["limit_checks"] for r in results
        ),
        "protected_checks": sum(
            r["protected_checks"] for r in results
        ),
        "maximum_restoration_error": max(
            (
                r["restoration_error"]
                for r in results
            ),
            default=None
        ),
        "results": results,
        "failures": failures
    }

    report = OUTPUT / "world_space_gaze_report.json"

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("UNIVERSAL WORLD SPACE GAZE SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key not in ("results", "failures"):

            print(key.upper(), ":", value)

    print("REPORT:", report)

    if failures:

        raise RuntimeError(
            "World space gaze validation failed"
        )

    print("TOONFORGE WORLD SPACE GAZE SUCCESS")


if __name__ == "__main__":

    main()
