
import bpy
import sys
import math
import json

from pathlib import Path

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

from adaptive_gaze_limits_engine import (
    AdaptiveGazeLimitsEngine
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

    adaptive = AdaptiveGazeLimitsEngine(gaze)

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

    angles = [
        -90, -45, -20, -12,
        -8, 0, 8, 12, 20, 45, 90
    ]

    pose_tests = 0
    eye_checks = 0
    envelope_checks = 0
    protected_checks = 0
    limited_checks = 0

    for yaw in angles:

        for pitch in angles:

            results = adaptive.apply(
                yaw, pitch
            )

            pose_tests += 1

            for side, state in results.items():

                yl = state["yaw_limit"]
                pl = state["pitch_limit"]

                assert 0 < yl <= 12.0
                assert 0 < pl <= 8.0

                assert abs(
                    state["yaw"]
                ) <= yl + TOLERANCE

                assert abs(
                    state["pitch"]
                ) <= pl + TOLERANCE

                envelope = (
                    state["yaw"] / yl
                ) ** 2 + (
                    state["pitch"] / pl
                ) ** 2

                assert envelope <= (
                    1.0 + TOLERANCE
                )

                envelope_checks += 1

                ctrl = gaze.controls[side]

                assert abs(
                    math.degrees(
                        ctrl.rotation_euler.z
                    ) - state["yaw"]
                ) <= TOLERANCE

                assert abs(
                    math.degrees(
                        ctrl.rotation_euler.x
                    ) + state["pitch"]
                ) <= TOLERANCE

                eye_checks += 1

                if state["limited"]:

                    limited_checks += 1

            for obj in protected:

                assert matrix_error(
                    obj.matrix_world,
                    original[obj.name]
                ) <= TOLERANCE

                protected_checks += 1

    adaptive.reset()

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

    for side, limits in adaptive.limits.items():

        print(
            side.upper(),
            "YAW LIMIT:",
            round(limits["yaw_limit"], 4),
            "PITCH LIMIT:",
            round(limits["pitch_limit"], 4)
        )

    print("POSE TESTS:", pose_tests)
    print("ENVELOPE VALIDATION: PASSED")
    print("PROTECTED GEOMETRY: PASSED")
    print("RESTORATION ERROR:", restoration_error)
    print("ADAPTIVE GAZE LIMITS: PASSED")

    return {
        "character": path.stem,
        "pose_tests": pose_tests,
        "eye_checks": eye_checks,
        "envelope_checks": envelope_checks,
        "protected_checks": protected_checks,
        "limited_checks": limited_checks,
        "restoration_error": restoration_error,
        "limits": adaptive.statistics()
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
                "error": repr(error)
            })

            print("FAILED:", path.stem, repr(error))

    summary = {
        "characters": len(paths),
        "passed": len(results),
        "failed": len(failures)
    }

    for key in (
        "pose_tests",
        "eye_checks",
        "envelope_checks",
        "protected_checks",
        "limited_checks"
    ):

        summary[key] = sum(
            r[key] for r in results
        )

    summary["maximum_restoration_error"] = max(
        (
            r["restoration_error"]
            for r in results
        ),
        default=None
    )

    summary["results"] = results
    summary["failures"] = failures

    report = (
        OUTPUT
        / "adaptive_gaze_limits_report.json"
    )

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("ADAPTIVE GAZE LIMITS SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key not in ("results", "failures"):

            print(key.upper(), ":", value)

    print("REPORT:", report)

    if failures:

        raise RuntimeError(
            "Adaptive gaze validation failed"
        )

    print("TOONFORGE ADAPTIVE GAZE LIMITS SUCCESS")


if __name__ == "__main__":

    main()
