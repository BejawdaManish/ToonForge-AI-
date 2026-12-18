import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from personality_engine import load_profile

from body_controller_engine import (
    build_body_controllers,
    matrix_error
)

from adaptive_torso_engine import AdaptiveTorsoEngine

from torso_motion_engine import TorsoMotionEngine

from adaptive_asymmetric_gesture_engine import (
    AdaptiveAsymmetricGestureEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

TOLERANCE = 0.0001

start = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

passed = 0
failed = 0
motion_tests = 0
pose_samples = 0
rotation_checks = 0
limit_checks = 0
stationary_checks = 0
gesture_checks = 0
inheritance_checks = 0
restore_checks = 0

maximum_error = 0.0

results = []

styles = (
    "balanced",
    "left_dominant",
    "right_dominant"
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

        profile = load_profile(template.stem)

        # Prepare the existing gesture engine
        # before extending its hierarchy.

        gestures = AdaptiveAsymmetricGestureEngine(
            rig,
            profile
        )

        body = build_body_controllers(
            scene,
            rig
        )

        torso = AdaptiveTorsoEngine(
            rig,
            profile
        )

        objects = {
            obj.name: obj
            for obj in rig["objects"]
        }

        groups = body["groups"]

        gestures.reset()
        torso.reset()

        protected = [
            rig["root"],
            rig["pelvis"]
        ]

        protected.extend(
            objects[name]
            for name in (
                groups["lower_body"]
                + groups["pelvis"]
            )
        )

        baseline = {
            obj.name: obj.matrix_world.copy()
            for obj in protected
        }

        torso_baseline = {
            obj.name: obj.matrix_world.copy()
            for obj in rig["objects"]
        }

        for motion in TorsoMotionEngine.MOTIONS:

            for frame in range(30):

                t = frame / 30.0

                style = styles[
                    (frame // 10) % len(styles)
                ]

                torso.reset()

                gestures.apply(
                    motion,
                    t,
                    style=style
                )

                arm_pose = {
                    obj.name: tuple(
                        obj.rotation_euler
                    )
                    for obj in gestures.controls
                }

                head_before = (
                    rig["head"].matrix_world.copy()
                )

                expected = torso.apply(
                    motion,
                    t
                )

                actual = tuple(
                    rig["torso"].rotation_euler
                )

                pose_samples += 1

                for axis in range(3):

                    error = abs(
                        actual[axis]
                        - expected[axis]
                    )

                    maximum_error = max(
                        maximum_error,
                        error
                    )

                    assert error <= TOLERANCE

                    rotation_checks += 1

                    assert abs(
                        math.degrees(actual[axis])
                    ) <= (
                        TorsoMotionEngine.LIMITS[axis]
                        + TOLERANCE
                    )

                    limit_checks += 1

                for obj in protected:

                    assert matrix_error(
                        baseline[obj.name],
                        obj.matrix_world
                    ) <= TOLERANCE, obj.name

                    stationary_checks += 1

                for obj in gestures.controls:

                    error = max(
                        abs(a - b)
                        for a, b in zip(
                            arm_pose[obj.name],
                            obj.rotation_euler
                        )
                    )

                    assert error <= TOLERANCE

                    gesture_checks += 1

                if max(
                    abs(v) for v in actual
                ) > 0.001:

                    assert matrix_error(
                        head_before,
                        rig["head"].matrix_world
                    ) > TOLERANCE

                    inheritance_checks += 1

            motion_tests += 1

        torso.reset()
        gestures.reset()

        for name, obj in objects.items():

            assert matrix_error(
                torso_baseline[name],
                obj.matrix_world
            ) <= TOLERANCE, name

            restore_checks += 1

        passed += 1

        results.append({
            "character": template.stem,
            "status": "passed"
        })

        print("TORSO ROTATION: PASSED")
        print("GESTURE PRESERVATION: PASSED")
        print("HEAD INHERITANCE: PASSED")
        print("LOWER BODY STABILITY: PASSED")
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
    "motion_tests": motion_tests,
    "pose_samples": pose_samples,
    "rotation_checks": rotation_checks,
    "limit_checks": limit_checks,
    "stationary_checks": stationary_checks,
    "gesture_checks": gesture_checks,
    "inheritance_checks": inheritance_checks,
    "restore_checks": restore_checks,
    "maximum_error": maximum_error,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "adaptive_torso_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE TORSO COMPATIBILITY SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

if failed:
    raise RuntimeError(
        "Adaptive torso compatibility failed"
    )

print("TOONFORGE ADAPTIVE TORSO SUCCESS")
