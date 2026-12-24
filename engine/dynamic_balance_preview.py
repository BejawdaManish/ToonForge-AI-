import bpy
import sys
import os

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from full_body_standing_engine import FullBodyStandingEngine
from dynamic_balance_engine import DynamicBalanceEngine


bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actor = load_character(
    scene,
    "A",
    "student_01"
)

assemble_full_body(scene, actor)

standing = FullBodyStandingEngine(actor)

standing.apply(
    strength=1.0,
    direction=0.0
)

engine = DynamicBalanceEngine(actor)

body = actor["objects"]["Body"]

original = body.matrix_world.copy()

cases = [
    ("NEUTRAL", 0.0),
    ("SLIGHT_SHIFT", 0.15),
    ("MODERATE_SHIFT", 0.35),
    ("LARGE_SHIFT", 0.70),
    ("EXTREME_SHIFT", 1.20),
    ("RECOVERY", 0.0)
]

results = []

print("=" * 60)
print("DYNAMIC BALANCE EVALUATION")
print("=" * 60)

try:

    for name, shift in cases:

        world = original.copy()

        world.translation += Vector(
            (shift, 0.0, 0.0)
        )

        body.matrix_world = world

        bpy.context.view_layer.update()

        result = engine.evaluate()

        results.append(result)

        print(
            name,
            "STATE:", result["state"],
            "RISK:", round(result["risk"], 4),
            "MARGIN:", round(
                result["balance_margin"], 4
            ),
            "CORRECTION:", tuple(
                round(v, 4)
                for v in result["correction"]
            )
        )

finally:

    body.matrix_world = original

    bpy.context.view_layer.update()

assert results[0]["state"] == "STABLE"

assert any(
    result["state"] == "UNSTABLE"
    for result in results
)

assert all(
    result["correction_magnitude"]
    <= engine.maximum_correction + 1e-6
    for result in results
)

engine.reset()

recovered = engine.evaluate()

assert recovered["state"] == "STABLE"

print("=" * 60)
print("DYNAMIC BALANCE SUMMARY")
print("=" * 60)

print("CASES:", len(results))

for state in ("STABLE", "AT_RISK", "UNSTABLE"):

    print(
        state + ":",
        sum(
            result["state"] == state
            for result in results
        )
    )

print(
    "MAXIMUM RISK:",
    max(result["risk"] for result in results)
)

print(
    "MAXIMUM CORRECTION:",
    max(
        result["correction_magnitude"]
        for result in results
    )
)

print("NEUTRAL BALANCE: PASSED")
print("INSTABILITY DETECTION: PASSED")
print("CORRECTION LIMITS: PASSED")
print("RESET RECOVERY: PASSED")
print("DYNAMIC BALANCE EVALUATION SUCCESS")
