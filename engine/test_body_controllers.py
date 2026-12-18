import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from body_controller_engine import (
    build_body_controllers,
    matrix_error
)

OUTPUT = ROOT / "outputs/body_language"

OUTPUT.mkdir(parents=True, exist_ok=True)

TOLERANCE = 0.0001

start = time.perf_counter()

results = []
passed = 0
failed = 0
movement_checks = 0
stationary_checks = 0
restore_checks = 0
maximum_error = 0.0

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

for template in templates:

    print("\n" + "=" * 60)
    print("CHARACTER:", template.stem)

    try:

        bpy.ops.wm.open_mainfile(
            filepath=str(template)
        )

        scene = bpy.context.scene

        rig = build_controllers(scene)

        body = build_body_controllers(
            scene,
            rig
        )

        maximum_error = max(
            maximum_error,
            body["maximum_error"]
        )

        torso = body["torso"]
        pelvis = body["pelvis"]
        root = rig["root"]

        assert torso.parent == pelvis
        assert pelvis.parent == root
        assert rig["head"].parent == torso

        for shoulder in rig["arms"].values():
            assert shoulder.parent == torso

        objects = {
            obj.name: obj
            for obj in rig["objects"]
        }

        groups = body["groups"]

        before = {
            name: obj.matrix_world.copy()
            for name, obj in objects.items()
        }

        root_before = root.matrix_world.copy()

        for axis in range(3):

            for angle in (-5, 5, 10):

                torso.rotation_euler = (0, 0, 0)

                torso.rotation_euler[axis] = (
                    math.radians(angle)
                )

                bpy.context.view_layer.update()

                moving = (
                    groups["head"]
                    + groups["arms"]
                    + groups["torso"]
                )

                stationary = (
                    groups["lower_body"]
                    + groups["pelvis"]
                )

                for name in moving:

                    error = matrix_error(
                        before[name],
                        objects[name].matrix_world
                    )

                    assert error > TOLERANCE, name

                    movement_checks += 1

                for name in stationary:

                    error = matrix_error(
                        before[name],
                        objects[name].matrix_world
                    )

                    assert error <= TOLERANCE, name

                    stationary_checks += 1

                assert matrix_error(
                    root_before,
                    root.matrix_world
                ) <= TOLERANCE

        torso.rotation_euler = (0, 0, 0)

        bpy.context.view_layer.update()

        for name, obj in objects.items():

            error = matrix_error(
                before[name],
                obj.matrix_world
            )

            assert error <= TOLERANCE, name

            restore_checks += 1

        passed += 1

        results.append({
            "character": template.stem,
            "status": "passed"
        })

        print("TORSO MOVEMENT: PASSED")
        print("LOWER BODY ISOLATION: PASSED")
        print("ROOT PRESERVATION: PASSED")
        print("REST POSE RESTORATION: PASSED")

    except Exception as error:

        failed += 1

        results.append({
            "character": template.stem,
            "status": "failed",
            "error": repr(error)
        })

        print("FAILED:", repr(error))

summary = {
    "characters": len(templates),
    "passed": passed,
    "failed": failed,
    "movement_checks": movement_checks,
    "stationary_checks": stationary_checks,
    "restore_checks": restore_checks,
    "maximum_rest_error": maximum_error,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "body_controller_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("BODY CONTROLLER COMPATIBILITY SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

if failed:
    raise RuntimeError(
        "Body controller compatibility failed"
    )

print("TOONFORGE BODY CONTROLLER SUCCESS")
