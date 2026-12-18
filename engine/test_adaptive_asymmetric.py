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

from adaptive_asymmetric_gesture_engine import (
    AdaptiveAsymmetricGestureEngine
)

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

GESTURES = (
    "talking",
    "angry",
    "confused",
    "happy",
    "surprised",
    "sad",
    "idle",
    "listen_neutral",
    "listen_confused",
    "listen_surprised",
    "listen_defensive",
    "listen_happy",
    "listen_sad"
)

TOLERANCE = 0.0001

start = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

passed = 0
failed = 0
gesture_tests = 0
pose_samples = 0
rotation_checks = 0
rest_checks = 0
isolation_checks = 0
limit_checks = 0

maximum_error = 0.0

results = []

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

        engine = AdaptiveAsymmetricGestureEngine(
            rig,
            profile
        )

        rest = engine.get_rest_pose()

        protected = [
            rig["root"],
            rig["head"]
        ]

        baseline = {
            obj.name: obj.matrix_world.copy()
            for obj in protected
        }

        for gesture in GESTURES:

            for frame in range(30):

                t = frame / 30.0

                engine.natural.apply(
                    gesture,
                    t,
                    strength=1.0
                )

                target = {
                    obj.name: tuple(obj.rotation_euler)
                    for obj in engine.controls
                }

                for style, pair in (
                    AsymmetricGestureEngine.STYLES.items()
                ):

                    weights = dict(
                        zip(("Left", "Right"), pair)
                    )

                    engine.apply(
                        gesture,
                        t,
                        style=style
                    )

                    pose_samples += 1

                    for obj in engine.controls:

                        name = obj.name

                        side = engine.controller_sides[name]

                        weight = weights[side]

                        expected = tuple(
                            a + (b - a) * weight
                            for a, b in zip(
                                rest[name],
                                target[name]
                            )
                        )

                        actual = tuple(
                            obj.rotation_euler
                        )

                        error = max(
                            abs(a - b)
                            for a, b in zip(
                                actual,
                                expected
                            )
                        )

                        maximum_error = max(
                            maximum_error,
                            error
                        )

                        assert error <= TOLERANCE

                        rotation_checks += 3

                        limit = engine.natural.limits[name]

                        assert all(
                            math.isfinite(v)
                            and abs(v) <= limit + TOLERANCE
                            for v in actual
                        )

                        limit_checks += 3

                        if weight == 0:

                            assert max(
                                abs(a - b)
                                for a, b in zip(
                                    actual,
                                    rest[name]
                                )
                            ) <= TOLERANCE

                            rest_checks += 1

                    for obj in protected:

                        before = baseline[obj.name]
                        after = obj.matrix_world

                        error = max(
                            abs(before[r][c] - after[r][c])
                            for r in range(4)
                            for c in range(4)
                        )

                        assert error <= TOLERANCE

                        isolation_checks += 1

            gesture_tests += len(
                AsymmetricGestureEngine.STYLES
            )

        engine.reset()

        passed += 1

        results.append({
            "character": template.stem,
            "status": "passed"
        })

        print("CHARACTER COMPATIBILITY: PASSED")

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
    "gesture_style_tests": gesture_tests,
    "pose_samples": pose_samples,
    "rotation_checks": rotation_checks,
    "joint_limit_checks": limit_checks,
    "rest_pose_checks": rest_checks,
    "isolation_checks": isolation_checks,
    "maximum_error": maximum_error,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "adaptive_asymmetric_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE ASYMMETRIC GESTURE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

if failed:
    raise RuntimeError(
        "Asymmetric compatibility failed"
    )

print("TOONFORGE ADAPTIVE ASYMMETRIC SUCCESS")
