import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import resolve_controllers
from personality_engine import load_profile
from natural_gesture_engine import NaturalGestureEngine

TOLERANCE = 0.0001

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


def error(a, b):

    return max(
        abs(x - y)
        for x, y in zip(a, b)
    )


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


start = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

results = []

gesture_tests = 0
frame_samples = 0
rotation_checks = 0
composition_checks = 0
isolation_checks = 0
rest_pose_checks = 0
repeat_checks = 0
disabled_checks = 0

for path in templates:

    bpy.ops.wm.open_mainfile(filepath=str(path))

    scene = bpy.context.scene

    rig = resolve_controllers(scene)

    profile = load_profile(path.stem)

    engine = NaturalGestureEngine(rig, profile)

    base = engine.get_rest_pose()

    root_before = rig["root"].matrix_world.copy()
    head_before = rig["head"].matrix_world.copy()

    protected = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
        if obj.parent not in engine.controls
    }

    for gesture in GESTURES:

        for frame in range(60):

            t = frame / 30.0

            # Capture the original gesture offsets.

            engine.gestures.apply(gesture, t)

            offsets = {
                obj.name: tuple(obj.rotation_euler)
                for obj in engine.controls
            }

            # Apply the combined natural gesture.

            engine.apply(gesture, t)

            for obj in engine.controls:

                actual = tuple(obj.rotation_euler)

                limit = engine.limits[obj.name]

                assert all(
                    math.isfinite(v) for v in actual
                )

                assert all(
                    abs(v) <= limit + TOLERANCE
                    for v in actual
                )

                rotation_checks += 1

                expected = tuple(
                    max(-limit, min(limit, a + b))
                    for a, b in zip(
                        base[obj.name],
                        offsets[obj.name]
                    )
                )

                assert error(
                    actual, expected
                ) <= TOLERANCE

                composition_checks += 1

            assert matrix_error(
                root_before,
                rig["root"].matrix_world
            ) <= TOLERANCE

            assert matrix_error(
                head_before,
                rig["head"].matrix_world
            ) <= TOLERANCE

            isolation_checks += 2

            for name, before in protected.items():

                assert matrix_error(
                    before,
                    scene.objects[name].matrix_world
                ) <= TOLERANCE

                isolation_checks += 1

            frame_samples += 1

        # Zero gesture strength must preserve resting pose.

        engine.apply(
            gesture,
            0.5,
            strength=0.0
        )

        for obj in engine.controls:

            assert error(
                obj.rotation_euler,
                base[obj.name]
            ) <= TOLERANCE

            rest_pose_checks += 1

        # Repeated application must not accumulate offsets.

        engine.apply(gesture, 0.5)

        first = {
            obj.name: tuple(obj.rotation_euler)
            for obj in engine.controls
        }

        engine.apply(gesture, 0.5)

        for obj in engine.controls:

            assert error(
                obj.rotation_euler,
                first[obj.name]
            ) <= TOLERANCE

            repeat_checks += 1

        gesture_tests += 1

    # Test disabled-gesture behaviour without changing config files.

    class DisabledGestureProfile:

        def __init__(self, original):
            self.original = original

        def __getattr__(self, name):
            return getattr(self.original, name)

        def enabled(self, feature):

            if feature == "gestures":
                return False

            return self.original.enabled(feature)

    disabled_profile = DisabledGestureProfile(profile)

    engine.reset()

    # Restore zero rotations before measuring proportions.

    engine.resting.reset()

    disabled = NaturalGestureEngine(
        rig,
        disabled_profile
    )

    disabled_base = disabled.get_rest_pose()

    for gesture in GESTURES:

        disabled.apply(gesture, 0.5)

        for obj in disabled.controls:

            assert error(
                obj.rotation_euler,
                disabled_base[obj.name]
            ) <= TOLERANCE

            disabled_checks += 1

    engine.reset()

    result = engine.statistics()

    result["gesture_tests"] = len(GESTURES)
    result["status"] = "passed"

    results.append(result)

    print("\nCHARACTER:", path.stem)
    print("PERSONALITY:", profile.type)
    print("GESTURES:", len(GESTURES))
    print("STATUS: PASSED")

summary = {
    "characters": len(results),
    "gestures": len(GESTURES),
    "gesture_tests": gesture_tests,
    "frame_samples": frame_samples,
    "rotation_checks": rotation_checks,
    "composition_checks": composition_checks,
    "isolation_checks": isolation_checks,
    "rest_pose_checks": rest_pose_checks,
    "repeat_checks": repeat_checks,
    "disabled_gesture_checks": disabled_checks,
    "passed": len(results),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

output = ROOT / "outputs/natural_pose"

output.mkdir(parents=True, exist_ok=True)

report = output / "natural_gesture_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("NATURAL GESTURE INTEGRATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE NATURAL GESTURE SUCCESS")
