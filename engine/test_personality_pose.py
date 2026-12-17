import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import resolve_controllers
from personality_engine import load_profile
from personality_pose_engine import PersonalityPoseEngine
from personality_pose_engine import RESTING_STRENGTHS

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

personalities = set()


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

    engine = PersonalityPoseEngine(rig, profile)

    engine.reset()

    personalities.add(profile.type)

    root_before = rig["root"].matrix_world.copy()
    head_before = rig["head"].matrix_world.copy()

    protected = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
        if obj.parent not in engine.engine.controls
    }

    assert engine.resting_strength == (
        RESTING_STRENGTHS[profile.type]
    )

    for multiplier in (0.0, 0.5, 1.0, 1.5):

        expected = engine.get_pose(multiplier)

        engine.apply(multiplier)

        for obj in engine.engine.controls:

            actual = tuple(obj.rotation_euler)

            assert all(
                math.isfinite(v) for v in actual
            )

            assert max(
                abs(a - b)
                for a, b in zip(
                    actual,
                    expected[obj.name]
                )
            ) <= TOLERANCE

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

    engine.reset()

    for obj in engine.engine.controls:

        assert max(
            abs(v) for v in obj.rotation_euler
        ) <= TOLERANCE

    result = engine.statistics()

    result["status"] = "passed"

    results.append(result)

    print("\nCHARACTER:", path.stem)

    for key, value in result.items():
        print(key.upper(), ":", value)

assert len(personalities) == 7
assert len(set(RESTING_STRENGTHS.values())) == 7

summary = {
    "characters": len(results),
    "personalities": len(personalities),
    "pose_tests": pose_tests,
    "rotation_checks": rotation_checks,
    "isolation_checks": isolation_checks,
    "passed": len(results),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

output = ROOT / "outputs/natural_pose"

output.mkdir(parents=True, exist_ok=True)

report = output / "personality_pose_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY RESTING POSE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PERSONALITY POSE SUCCESS")
