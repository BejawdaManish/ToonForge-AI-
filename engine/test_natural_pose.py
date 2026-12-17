import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import resolve_controllers
from natural_pose_engine import NaturalPoseEngine

TOLERANCE = 0.0001


def matrix_error(before, after):

    return max(
        abs(before[r][c] - after[r][c])
        for r in range(4)
        for c in range(4)
    )


def test_character(path):

    bpy.ops.wm.open_mainfile(filepath=str(path))

    scene = bpy.context.scene

    rig = resolve_controllers(scene)

    engine = NaturalPoseEngine(rig)

    engine.reset()

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
    }

    root_before = rig["root"].matrix_world.copy()
    head_before = rig["head"].matrix_world.copy()

    protected = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
        if obj.parent not in engine.controls
    }

    rotation_checks = 0
    isolation_checks = 0
    pose_tests = 0

    for strength in (0.0, 0.25, 0.5, 0.75, 1.0):

        expected = engine.apply(strength)

        for obj in engine.controls:

            actual = tuple(obj.rotation_euler)
            target = expected[obj.name]

            error = max(
                abs(a - b)
                for a, b in zip(actual, target)
            )

            assert error <= TOLERANCE
            assert all(math.isfinite(v) for v in actual)

            rotation_checks += 1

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

    # Repeated application must not accumulate rotations.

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

    # Confirm that the pose actually moves arm geometry.

    moved = sum(
        matrix_error(
            before,
            scene.objects[name].matrix_world
        ) > TOLERANCE
        for name, before in original.items()
    )

    assert moved > 0

    # Restore the original pose.

    engine.reset()

    maximum_error = max(
        matrix_error(
            before,
            scene.objects[name].matrix_world
        )
        for name, before in original.items()
    )

    assert maximum_error <= TOLERANCE

    result = {
        "character": path.stem,
        "controllers": len(engine.controls),
        "pose_tests": pose_tests,
        "rotation_checks": rotation_checks,
        "isolation_checks": isolation_checks,
        "moved_objects": moved,
        "restoration_error": maximum_error,
        "status": "passed"
    }

    print("\nCHARACTER:", path.stem)

    for key, value in result.items():
        print(key.upper(), ":", value)

    return result


start = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

results = []

for path in templates:

    try:

        results.append(test_character(path))

    except Exception as exc:

        results.append({
            "character": path.stem,
            "status": "failed",
            "error": str(exc)
        })

        print("FAILED:", path.stem, repr(exc))

passed = [
    r for r in results
    if r["status"] == "passed"
]

summary = {
    "characters": len(results),
    "passed": len(passed),
    "failed": len(results) - len(passed),
    "controllers": sum(
        r["controllers"] for r in passed
    ),
    "pose_tests": sum(
        r["pose_tests"] for r in passed
    ),
    "rotation_checks": sum(
        r["rotation_checks"] for r in passed
    ),
    "isolation_checks": sum(
        r["isolation_checks"] for r in passed
    ),
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

output = ROOT / "outputs/natural_pose"
output.mkdir(parents=True, exist_ok=True)

report = output / "compatibility_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("NATURAL POSE COMPATIBILITY SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)

if summary["failed"]:
    raise RuntimeError("Natural pose compatibility failed")

print("TOONFORGE NATURAL POSE SUCCESS")
