import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from body_controller_engine import build_body_controllers
from pelvis_calibration_engine import PelvisCalibrationEngine

started = time.perf_counter()

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

results = []

protected_checks = 0
dimension_checks = 0
limit_checks = 0
determinism_checks = 0

maximum_error = 0.0

for path in templates:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(scene, "A", path.stem)

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(scene, rig, actor)

    bpy.context.view_layer.update()

    baseline = {
        obj.name: obj.matrix_world.copy()
        for obj in actor["collection"].objects
    }

    engine = PelvisCalibrationEngine(rig, actor)

    result = engine.measure()

    assert result == engine.measure()

    determinism_checks += 1

    for key in (
        "body_height",
        "waist_width",
        "waist_depth",
        "waist_height",
        "stance_width"
    ):

        assert math.isfinite(result[key])
        assert result[key] > 0

        dimension_checks += 1

    for value, ratio in zip(
        result["location_limits"],
        (0.008, 0.003, 0.002)
    ):

        assert 0 < value <= result["body_height"] * ratio + 1e-8

        limit_checks += 1

    for obj in actor["collection"].objects:

        before = baseline[obj.name]
        after = obj.matrix_world

        error = max(
            abs(before[r][c] - after[r][c])
            for r in range(4)
            for c in range(4)
        )

        assert error <= 0.0001

        maximum_error = max(maximum_error, error)

        protected_checks += 1

    results.append({
        "character": path.stem,
        **result
    })

    print("=" * 60)
    print("CHARACTER:", path.stem)

    for key, value in result.items():
        print(key.upper(), ":", value)

    print("CALIBRATION: PASSED")

summary = {
    "characters": len(results),
    "passed": len(results),
    "failed": 0,
    "dimension_checks": dimension_checks,
    "limit_checks": limit_checks,
    "determinism_checks": determinism_checks,
    "protected_checks": protected_checks,
    "maximum_error": maximum_error,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

report = output / "pelvis_calibration_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "characters": results
    }, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL PELVIS CALIBRATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PELVIS CALIBRATION SUCCESS")