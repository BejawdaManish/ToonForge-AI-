
import bpy
import sys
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

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/gaze"

TOLERANCE = 0.0001


def snapshot(objects):

    bpy.context.view_layer.update()

    return {
        obj.name: obj.matrix_world.copy()
        for obj in objects
    }


def verify(objects, expected):

    error = max(
        matrix_error(
            obj.matrix_world,
            expected[obj.name]
        )
        for obj in objects
    )

    assert error <= TOLERANCE, (
        f"Protected geometry changed: {error}"
    )

    return error


def test_character(path):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(1)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    apply_expression(face, NEUTRAL)

    original = snapshot(rig["objects"])

    gaze = GazeControllerEngine(
        scene, rig, face
    )

    verify(rig["objects"], original)

    moving = [
        obj
        for objects in gaze.components.values()
        for obj in objects
    ]

    protected = [
        obj for obj in rig["objects"]
        if obj not in moving
    ]

    protected_pose = snapshot(protected)

    poses = [
        (-12, 0),
        (12, 0),
        (0, 8),
        (0, -8),
        (-8, 5),
        (8, -5),
        (0, 0)
    ]

    checks = 0

    for yaw, pitch in poses:

        gaze.apply(yaw, pitch)

        verify(protected, protected_pose)

        checks += len(protected)

        if yaw != 0 or pitch != 0:

            for obj in moving:

                error = matrix_error(
                    obj.matrix_world,
                    original[obj.name]
                )

                assert error > TOLERANCE, (
                    f"No gaze movement: {obj.name}"
                )

    gaze.reset()

    verify(rig["objects"], original)

    # Independent left-eye movement.

    right_before = snapshot(
        gaze.components["Right"]
    )

    gaze.set_rotation("Left", yaw=10)

    verify(
        gaze.components["Right"],
        right_before
    )

    gaze.reset()

    # Independent right-eye movement.

    left_before = snapshot(
        gaze.components["Left"]
    )

    gaze.set_rotation("Right", yaw=-10)

    verify(
        gaze.components["Left"],
        left_before
    )

    gaze.reset()

    # Blinking compatibility with active gaze.

    gaze.apply(8, 4)

    rotations = {
        side: tuple(ctrl.rotation_euler)
        for side, ctrl in gaze.controls.items()
    }

    open_heights = {
        side: scene.objects[
            f"{side}_Eye"
        ].dimensions.z
        for side in gaze.SIDES
    }

    apply_expression(
        face, NEUTRAL, blink=0.07
    )

    bpy.context.view_layer.update()

    for side in gaze.SIDES:

        height = scene.objects[
            f"{side}_Eye"
        ].dimensions.z

        ratio = height / open_heights[side]

        assert ratio < 0.15

        assert tuple(
            gaze.controls[side].rotation_euler
        ) == rotations[side]

    apply_expression(face, NEUTRAL)

    gaze.reset()

    bpy.context.view_layer.update()

    error = verify(rig["objects"], original)

    print("CHARACTER:", path.stem)
    print("POSE TESTS:", len(poses))
    print("INDEPENDENT EYES: PASSED")
    print("BLINK COMPATIBILITY: PASSED")
    print("PROTECTED GEOMETRY: PASSED")
    print("RESTORATION ERROR:", error)
    print("GAZE CONTROLLER: PASSED")

    return {
        "character": path.stem,
        "controllers": 2,
        "components": 6,
        "pose_tests": len(poses),
        "protected_checks": checks,
        "restoration_error": error
    }


def main():

    OUTPUT.mkdir(
        parents=True, exist_ok=True
    )

    results = []
    failures = []

    paths = sorted(ASSETS.glob("*.blend"))

    assert paths, "No character templates"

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

            print("FAILED:", path.stem, error)

    summary = {
        "characters": len(paths),
        "passed": len(results),
        "failed": len(failures),
        "controllers": sum(
            r["controllers"] for r in results
        ),
        "components": sum(
            r["components"] for r in results
        ),
        "pose_tests": sum(
            r["pose_tests"] for r in results
        ),
        "protected_checks": sum(
            r["protected_checks"] for r in results
        ),
        "results": results,
        "failures": failures
    }

    report = OUTPUT / "gaze_controller_report.json"

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("UNIVERSAL GAZE CONTROLLER SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key not in ("results", "failures"):

            print(key.upper(), ":", value)

    print("REPORT:", report)

    if failures:

        raise RuntimeError(
            "Universal gaze controller test failed"
        )

    print("TOONFORGE GAZE CONTROLLER SUCCESS")


if __name__ == "__main__":

    main()
