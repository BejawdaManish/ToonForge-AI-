import os
import sys

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

import math
import time
import traceback

import bpy

sys.path.insert(0, "engine")

from personality_engine import load_all_profiles
from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from production_turning_engine import ProductionTurningEngine
from emotional_turning_clock import EmotionalTurningClock
from personality_turning_motion_engine import PersonalityTurningMotionEngine


profiles = load_all_profiles()

passed = 0
failures = []
checks = 0

maximum_target_error = 0.0
maximum_penetration = 0.0
maximum_root_error = 0.0

started = time.perf_counter()

for character_id, profile in profiles.items():

    try:

        bpy.ops.wm.read_factory_settings(
            use_empty=True
        )

        scene = bpy.context.scene

        actor = load_character(
            scene, "A", character_id
        )

        assemble_full_body(scene, actor)

        build_body_controllers(
            scene,
            actor["rig"],
            actor=actor
        )

        bpy.context.view_layer.update()

        for angle in (-180.0, -90.0, 90.0, 180.0):

            personality_bias = (
                PersonalityTurningMotionEngine(
                    character_id
                ).bias
            )

            biases = {
                frame: max(
                    -0.25,
                    min(
                        0.25,
                        personality_bias
                        + 0.15 * math.sin(
                            2.0 * math.pi * frame / 120.0
                        )
                    )
                )
                for frame in range(121)
            }

            clock = EmotionalTurningClock(
                duration=4.0,
                frame_biases=biases,
                fps=30
            )

            assert not clock.constant_bias

            engine = ProductionTurningEngine(
                actor,
                angle=angle,
                duration=4.0,
                personality_movement=True,
                emotional_clock=clock
            )

            assert engine.emotional_clock is clock
            assert engine.emotional_step_timing

            baseline = engine.capture_baseline()

            try:

                for frame in range(121):

                    elapsed = frame / 30.0

                    result = engine.apply(elapsed)

                    timing = clock.evaluate(
                        elapsed / 4.0
                    )

                    motion = engine.turn.evaluate(elapsed)

                    assert abs(
                        timing["adjusted_progress"]
                        - motion["adjusted_progress"]
                    ) < 1e-12

                    assert result["failed"] == 0

                    assert result["maximum_target_error"] <= 0.0001

                    assert result["maximum_penetration"] <= 0.0001

                    assert result["root_error"] <= 0.0001

                    maximum_target_error = max(
                        maximum_target_error,
                        result["maximum_target_error"]
                    )

                    maximum_penetration = max(
                        maximum_penetration,
                        result["maximum_penetration"]
                    )

                    maximum_root_error = max(
                        maximum_root_error,
                        result["root_error"]
                    )

                    checks += 1

                final = engine.turn.evaluate(4.0)

                assert math.isclose(
                    final["rotation_degrees"],
                    angle,
                    abs_tol=1e-9
                )

                assert final["completed"]

                assert engine.personality_motion is not None

            finally:

                engine.restore_baseline(baseline)

        passed += 1

        print(
            character_id,
            profile.type,
            "PASSED"
        )

    except Exception as exc:

        failures.append({
            "character": character_id,
            "error": str(exc)
        })

        print(character_id, "FAILED")

        traceback.print_exc()


print("=" * 60)
print("EMOTIONAL PHYSICAL TURNING SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(profiles))
print("PASSED:", passed)
print("FAILED:", len(failures))
print("FRAME CHECKS:", checks)
print("MAXIMUM TARGET ERROR:", maximum_target_error)
print("MAXIMUM PENETRATION:", maximum_penetration)
print("MAXIMUM ROOT ERROR:", maximum_root_error)
print("EXECUTION TIME:", time.perf_counter() - started)
print("FAILURES:", failures)

assert passed == 11
assert not failures

print("TOONFORGE EMOTIONAL PHYSICAL TURNING SUCCESS")
