import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers
)

from personality_engine import load_profile

from body_controller_engine import (
    build_body_controllers,
    matrix_error
)

from adaptive_asymmetric_gesture_engine import (
    AdaptiveAsymmetricGestureEngine
)

from adaptive_weight_shift_engine import (
    AdaptiveWeightShiftEngine
)

from torso_motion_engine import (
    TorsoMotionEngine
)

from posture_compensation_engine import (
    PostureCompensationEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

TOLERANCE = 0.0001

start = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

passed = 0
failed = 0
motion_tests = 0
samples = 0
rotation_checks = 0
limit_checks = 0
stationary_checks = 0
gesture_checks = 0
inheritance_checks = 0
neutral_checks = 0
restore_checks = 0
limited_samples = 0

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

        # Initialize gesture engine before
        # extending the controller hierarchy.

        gestures = AdaptiveAsymmetricGestureEngine(
            rig,
            profile
        )

        body = build_body_controllers(
            scene,
            rig
        )

        engine = AdaptiveWeightShiftEngine(
            rig,
            profile
        )

        gestures.reset()
        engine.reset()

        objects = {
            obj.name: obj
            for obj in rig["objects"]
        }

        groups = body["groups"]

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

        protected_baseline = {
            obj.name: obj.matrix_world.copy()
            for obj in protected
        }

        rest_baseline = {
            obj.name: obj.matrix_world.copy()
            for obj in rig["objects"]
        }

        for motion in TorsoMotionEngine.MOTIONS:

            for frame in range(30):

                t = frame / 30.0

                style = styles[
                    (frame // 10) % 3
                ]

                engine.reset()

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

                for phase in (
                    0.0,
                    math.pi / 2,
                    math.pi
                ):

                    result = engine.apply(
                        motion,
                        t,
                        phase_offset=phase
                    )

                    actual = tuple(
                        rig["torso"].rotation_euler
                    )

                    samples += 1

                    if result["limited"]:
                        limited_samples += 1

                    for axis in range(3):

                        expected = result[
                            "rotation"
                        ][axis]

                        error = abs(
                            actual[axis] - expected
                        )

                        maximum_error = max(
                            maximum_error,
                            error
                        )

                        assert math.isfinite(
                            actual[axis]
                        )

                        assert error <= TOLERANCE

                        rotation_checks += 1

                        assert abs(actual[axis]) <= (
                            PostureCompensationEngine
                            .LIMITS[axis]
                            + TOLERANCE
                        )

                        limit_checks += 1

                    for obj in protected:

                        assert matrix_error(
                            protected_baseline[obj.name],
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

                # Disabling weight shift must
                # preserve the original torso pose.

                neutral = engine.apply(
                    motion,
                    t,
                    shift_strength=0.0
                )

                base = engine.torso_engine.evaluate(
                    motion,
                    t
                )

                assert all(
                    abs(a - b) <= TOLERANCE
                    for a, b in zip(
                        neutral["rotation"],
                        base
                    )
                )

                assert neutral["bias"] == 0.0

                neutral_checks += 1

            motion_tests += 1

        engine.reset()
        gestures.reset()

        for name, obj in objects.items():

            assert matrix_error(
                rest_baseline[name],
                obj.matrix_world
            ) <= TOLERANCE, name

            restore_checks += 1

        passed += 1

        results.append({
            "character": template.stem,
            "status": "passed"
        })

        print("POSTURE COMPENSATION: PASSED")
        print("ROTATION LIMITS: PASSED")
        print("GESTURE PRESERVATION: PASSED")
        print("HEAD INHERITANCE: PASSED")
        print("FOOT STABILITY: PASSED")
        print("RESTORATION: PASSED")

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
    "pose_samples": samples,
    "rotation_checks": rotation_checks,
    "limit_checks": limit_checks,
    "stationary_checks": stationary_checks,
    "gesture_checks": gesture_checks,
    "inheritance_checks": inheritance_checks,
    "neutral_checks": neutral_checks,
    "restore_checks": restore_checks,
    "limited_samples": limited_samples,
    "maximum_error": maximum_error,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "adaptive_weight_shift_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE WEIGHT SHIFT SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

if failed:
    raise RuntimeError(
        "Adaptive weight shift compatibility failed"
    )

print("TOONFORGE ADAPTIVE WEIGHT SHIFT SUCCESS")
