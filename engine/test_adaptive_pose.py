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
from adaptive_pose_engine import AdaptivePoseEngine
from natural_pose_engine import JOINT_LIMITS

TOLERANCE = 0.0001

start = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

results = []

rotation_checks = 0
isolation_checks = 0
pose_tests = 0
adaptation_checks = 0
adapted_rotations = 0


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


for path in templates:

    bpy.ops.wm.open_mainfile(filepath=str(path))

    scene = bpy.context.scene

    rig = resolve_controllers(scene)

    profile = load_profile(path.stem)

    engine = AdaptivePoseEngine(rig, profile)

    engine.reset()

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
    }

    protected = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
        if obj.parent not in engine.controls
    }

    root_before = rig["root"].matrix_world.copy()
    head_before = rig["head"].matrix_world.copy()

    for multiplier in (0.0, 0.5, 1.0, 1.5, 2.0):

        base = engine.personality.get_pose(multiplier)

        expected = engine.get_pose(multiplier)

        engine.apply(multiplier)

        for side in ("Left", "Right"):

            for group, joint in (
                ("arms", "shoulder"),
                ("elbows", "elbow"),
                ("hands", "wrist")
            ):

                obj = rig[group][side]

                actual = tuple(obj.rotation_euler)

                target = expected[obj.name]

                limit = JOINT_LIMITS[group]

                scale = engine.scales[side][joint]

                assert all(
                    math.isfinite(v) for v in actual
                )

                assert all(
                    abs(v) <= limit + TOLERANCE
                    for v in actual
                )

                assert max(
                    abs(a - b)
                    for a, b in zip(actual, target)
                ) <= TOLERANCE

                rotation_checks += 1

                independently_scaled = tuple(
                    max(-limit, min(limit, v * scale))
                    for v in base[obj.name]
                )

                assert max(
                    abs(a - b)
                    for a, b in zip(
                        actual,
                        independently_scaled
                    )
                ) <= TOLERANCE

                adaptation_checks += 1

                if max(
                    abs(a - b)
                    for a, b in zip(
                        actual,
                        base[obj.name]
                    )
                ) > TOLERANCE:

                    adapted_rotations += 1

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

        pose_tests += 1

    # Verify repeated application.

    first = engine.apply(1.0)
    second = engine.apply(1.0)

    assert first == second

    for obj in engine.controls:

        assert max(
            abs(a - b)
            for a, b in zip(
                obj.rotation_euler,
                first[obj.name]
            )
        ) <= TOLERANCE

    # Verify original geometry restoration.

    engine.reset()

    restoration_error = max(
        matrix_error(
            before,
            scene.objects[name].matrix_world
        )
        for name, before in original.items()
    )

    assert restoration_error <= TOLERANCE

    result = engine.statistics()

    result["restoration_error"] = restoration_error
    result["status"] = "passed"

    results.append(result)

    print("\nCHARACTER:", path.stem)
    print("PERSONALITY:", profile.type)
    print("RESTING STRENGTH:",
          engine.personality.resting_strength)
    print("SCALES:", engine.scales)
    print("RESTORATION ERROR:", restoration_error)
    print("STATUS: PASSED")

assert adapted_rotations > 0

summary = {
    "characters": len(results),
    "pose_tests": pose_tests,
    "rotation_checks": rotation_checks,
    "adaptation_checks": adaptation_checks,
    "adapted_rotations": adapted_rotations,
    "isolation_checks": isolation_checks,
    "passed": len(results),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

output = ROOT / "outputs/natural_pose"

output.mkdir(parents=True, exist_ok=True)

report = output / "adaptive_pose_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE RESTING POSE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE ADAPTIVE POSE SUCCESS")
