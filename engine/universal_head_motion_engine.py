import bpy
import math
import sys
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import resolve_controllers

from universal_controller_engine import is_head_component

TOLERANCE = 0.0001


def resolve_head_controller(scene):

    rig = resolve_controllers(scene)

    head = rig["head"]
    root = rig["root"]

    if head.parent != root:
        raise RuntimeError("Invalid head hierarchy")

    if head.rotation_mode != "XYZ":
        raise RuntimeError("Invalid rotation mode")

    components = [
        obj for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
        and is_head_component(obj)
    ]

    if not components:
        raise RuntimeError("No head components")

    for obj in components:

        if obj.parent != head:
            raise RuntimeError(
                f"Invalid head attachment: {obj.name}"
            )

    return rig, components


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def apply_head_rotation(head, rotation,
                        intensity=1.0):

    if len(rotation) != 3:
        raise ValueError("Expected three axes")

    if not all(
        math.isfinite(v)
        for v in (*rotation, intensity)
    ):
        raise ValueError("Invalid rotation input")

    intensity = max(
        0.0, min(2.0, intensity)
    )

    limits = (20.0, 20.0, 25.0)

    head.rotation_euler = tuple(
        math.radians(
            max(-limit, min(limit, value * intensity))
        )
        for value, limit in zip(rotation, limits)
    )


def test_character(path):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig, components = resolve_head_controller(scene)

    head = rig["head"]

    head.rotation_euler = (0, 0, 0)

    bpy.context.view_layer.update()

    component_names = {
        obj.name for obj in components
    }

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
    }

    inverse = head.matrix_world.inverted()

    relative = {
        obj.name: inverse @ obj.matrix_world
        for obj in components
    }

    poses = [
        (10, 0, 0),
        (-10, 0, 0),
        (0, 15, 0),
        (0, -15, 0),
        (0, 0, 15),
        (0, 0, -15),
        (8, 10, -5),
        (-8, -10, 5),
        (0, 0, 0)
    ]

    maximum_face_error = 0.0
    maximum_body_error = 0.0

    face_checks = 0
    body_checks = 0

    for pose in poses:

        apply_head_rotation(head, pose)

        bpy.context.view_layer.update()

        inverse = head.matrix_world.inverted()

        for obj in components:

            actual = inverse @ obj.matrix_world

            error = matrix_error(
                relative[obj.name],
                actual
            )

            maximum_face_error = max(
                maximum_face_error, error
            )

            if error > TOLERANCE:
                raise RuntimeError(
                    f"Facial geometry changed: {obj.name}"
                )

            face_checks += 1

        for name, before in original.items():

            if name in component_names:
                continue

            error = matrix_error(
                before,
                scene.objects[name].matrix_world
            )

            maximum_body_error = max(
                maximum_body_error, error
            )

            if error > TOLERANCE:
                raise RuntimeError(
                    f"Body movement detected: {name}"
                )

            body_checks += 1

        if any(pose):

            movement = matrix_error(
                original["Head"],
                scene.objects["Head"].matrix_world
            )

            if movement < TOLERANCE:
                raise RuntimeError("Head did not move")

    apply_head_rotation(head, (0, 0, 0))

    bpy.context.view_layer.update()

    rest_error = max(
        matrix_error(
            before,
            scene.objects[name].matrix_world
        )
        for name, before in original.items()
    )

    if rest_error > TOLERANCE:
        raise RuntimeError("Rest pose mismatch")

    print("CHARACTER:", path.stem)
    print("HEAD COMPONENTS:", len(components))
    print("HEAD POSES:", len(poses))
    print("FACIAL CHECKS:", face_checks)
    print("BODY CHECKS:", body_checks)
    print("MAXIMUM FACIAL ERROR:", maximum_face_error)
    print("MAXIMUM BODY ERROR:", maximum_body_error)
    print("REST POSE ERROR:", rest_error)
    print("HEAD COMPATIBILITY: PASSED")

    return {
        "character": path.stem,
        "head_components": len(components),
        "poses": len(poses),
        "facial_checks": face_checks,
        "body_checks": body_checks,
        "maximum_facial_error": maximum_face_error,
        "maximum_body_error": maximum_body_error,
        "rest_pose_error": rest_error,
        "status": "passed"
    }


def main():

    templates = sorted(
        (ROOT / "assets/characters/templates")
        .glob("*.blend")
    )

    if not templates:
        raise RuntimeError("No templates found")

    results = []

    for path in templates:

        print("\n" + "=" * 60)

        try:

            results.append(test_character(path))

        except Exception as exc:

            print("CHARACTER:", path.stem)
            print("HEAD COMPATIBILITY: FAILED")
            print("ERROR:", str(exc))

            results.append({
                "character": path.stem,
                "status": "failed",
                "error": str(exc)
            })

    passed = sum(
        r["status"] == "passed"
        for r in results
    )

    failed = len(results) - passed

    output = ROOT / "outputs/universal_head_motion"

    output.mkdir(parents=True, exist_ok=True)

    report = output / "head_controller_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TOONFORGE UNIVERSAL HEAD CONTROLLER SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(results))
    print("PASSED:", passed)
    print("FAILED:", failed)

    print("POSE TESTS:", sum(
        r.get("poses", 0) for r in results
    ))

    print("FACIAL CHECKS:", sum(
        r.get("facial_checks", 0) for r in results
    ))

    print("BODY CHECKS:", sum(
        r.get("body_checks", 0) for r in results
    ))

    print("REPORT:", report)

    if failed:
        raise RuntimeError(
            "Head controller compatibility failed"
        )

    print("TOONFORGE UNIVERSAL HEAD CONTROLLER SUCCESS")


if __name__ == "__main__":
    main()
