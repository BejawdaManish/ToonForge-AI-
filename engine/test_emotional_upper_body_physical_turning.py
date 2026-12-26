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
from emotional_turning_upper_body_engine import EmotionalTurningUpperBodyEngine
from personality_turning_motion_engine import PersonalityTurningMotionEngine


profiles = load_all_profiles()

passed = 0
failures = []
checks = 0

dynamic_checks = 0
endpoint_checks = 0
rotation_checks = 0
protected_checks = 0

maximum_torso = 0.0
maximum_head_yaw = 0.0
maximum_head_pitch = 0.0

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

            profiles_by_frame = {}

            for frame in range(121):

                x = frame / 120.0

                profiles_by_frame[frame] = {
                    "torso_multiplier":
                        1.0 + 0.15 * math.sin(
                            2.0 * math.pi * x
                        ),
                    "head_multiplier":
                        1.0 + 0.25 * math.sin(
                            2.0 * math.pi * x
                        )
                }

            upper_body = EmotionalTurningUpperBodyEngine(
                duration=4.0,
                frame_profiles=profiles_by_frame,
                fps=30
            )

            engine = ProductionTurningEngine(
                actor,
                angle=angle,
                duration=4.0,
                personality_movement=True,
                emotional_clock=clock,
                emotional_upper_body=upper_body
            )

            assert engine.emotional_clock is clock
            assert engine.emotional_step_timing

            assert engine.emotional_upper_body is upper_body

            baseline = engine.capture_baseline()

            try:

                for frame in range(121):

                    elapsed = frame / 30.0

                    result = engine.apply(elapsed)

                    data = result["data"]

                    body = data["body"]
                    head = data["head"]

                    torso = body["torso_twist_degrees"]
                    yaw = head["head_yaw_degrees"]
                    pitch = head["head_pitch_degrees"]

                    assert math.isfinite(torso)
                    assert math.isfinite(yaw)
                    assert math.isfinite(pitch)

                    assert abs(torso) <= 25.0 + 1e-9
                    assert abs(yaw) <= 45.0 + 1e-9
                    assert abs(pitch) <= 10.0 + 1e-9

                    maximum_torso = max(
                        maximum_torso, abs(torso)
                    )

                    maximum_head_yaw = max(
                        maximum_head_yaw, abs(yaw)
                    )

                    maximum_head_pitch = max(
                        maximum_head_pitch, abs(pitch)
                    )

                    rotation_checks += 3

                    if frame in (0, 120):

                        assert abs(torso) < 1e-8
                        assert abs(yaw) < 1e-8
                        assert abs(pitch) < 1e-8

                        endpoint_checks += 3

                    # Compare with emotional upper-body disabled,
                    # without changing the emotional turning clock.

                    body_engine = next(
                        value
                        for value in vars(engine).values()
                        if hasattr(value, "foot_engine")
                        and hasattr(value, "emotional_upper_body")
                    )

                    active = body_engine.emotional_upper_body

                    try:

                        body_engine.emotional_upper_body = None

                        reference = engine.evaluate(elapsed)

                    finally:

                        body_engine.emotional_upper_body = active

                    reference_body = reference["body"]
                    reference_head = reference["head"]

                    for key in (
                        "feet",
                        "pelvis_translation",
                        "pelvis_heading_degrees",
                        "pelvis_tilt_degrees",
                        "left_weight",
                        "right_weight",
                        "support_side"
                    ):

                        assert body[key] == reference_body[key]

                        protected_checks += 1

                    for side in ("Left", "Right"):

                        actual = data["targets"][side]
                        expected = reference["targets"][side]

                        assert engine.matrix_error(
                            actual, expected
                        ) <= 1e-9

                        protected_checks += 1

                    if (
                        abs(
                            torso
                            - reference_body["torso_twist_degrees"]
                        ) > 1e-8
                        or abs(
                            yaw
                            - reference_head["head_yaw_degrees"]
                        ) > 1e-8
                        or abs(
                            pitch
                            - reference_head["head_pitch_degrees"]
                        ) > 1e-8
                    ):

                        dynamic_checks += 1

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
print("EMOTIONAL UPPER BODY PHYSICAL TURNING SUMMARY")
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

print("DYNAMIC_UPPER_BODY_CHECKS:", dynamic_checks)
print("ROTATION_CHECKS:", rotation_checks)
print("ENDPOINT_CHECKS:", endpoint_checks)
print("PROTECTED_CHECKS:", protected_checks)

print("MAXIMUM_TORSO_TWIST:", maximum_torso)
print("MAXIMUM_HEAD_YAW:", maximum_head_yaw)
print("MAXIMUM_HEAD_PITCH:", maximum_head_pitch)

assert dynamic_checks > 0

assert passed == 11
assert not failures

print("TOONFORGE EMOTIONAL UPPER BODY PHYSICAL TURNING SUCCESS")
