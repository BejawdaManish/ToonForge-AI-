import math
import json
import time
import sys

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "engine"))

from attention_stabilization_engine import (
    AttentionStabilizationEngine
)

from conversational_attention_engine import (
    ConversationalAttentionEngine
)

from test_conversational_attention import create_actor

import bpy


def main():

    started = time.perf_counter()

    bpy.ops.wm.read_factory_settings(use_empty=True)

    actors = [
        create_actor("A", -2, 0),
        create_actor("B", 0, -2),
        create_actor("C", 2, 0)
    ]

    bpy.context.view_layer.update()

    timeline = [
        {
            "speaker": actor,
            "start": start,
            "end": end,
            "text": f"Dialogue from {actor}",
            "emotion": "neutral"
        }
        for actor, start, end in [
            ("A", 0.0, 2.0),
            ("B", 2.0, 4.0),
            ("C", 4.0, 6.0),
            ("A", 6.5, 8.0),
            ("B", 8.0, 8.1),
            ("C", 8.1, 10.0)
        ]
    ]

    counts = {
        "frame_checks": 0,
        "direction_checks": 0,
        "speed_checks": 0,
        "continuity_checks": 0,
        "deterministic_checks": 0,
        "convergence_checks": 0,
        "protected_checks": 0,
        "opposite_direction_checks": 0,
        "reset_checks": 0,
        "invalid_input_checks": 0
    }

    limited_frames = 0
    maximum_raw_jump = 0.0
    maximum_stabilized_jump = 0.0
    maximum_speed = 0.0

    for duration in (0.20, 0.35, 0.50):

        attention = ConversationalAttentionEngine(
            actors, timeline, duration
        )

        for fps in (24, 30, 60):

            stabilizer = AttentionStabilizationEngine(
                maximum_speed=120.0
            )

            duplicate = AttentionStabilizationEngine(
                maximum_speed=120.0
            )

            previous = {}
            previous_raw = {}

            dt = 1.0 / fps

            for frame in range(12 * fps + 1):

                t = frame / fps

                counts["frame_checks"] += 1

                for actor in actors:

                    actor_id = actor["actor_id"]

                    head = actor["rig"]["head"]

                    original = head.matrix_world.copy()

                    state = attention.evaluate(
                        actor_id, t
                    )

                    raw = state["direction"]

                    result = stabilizer.update(
                        actor_id, raw, dt
                    )

                    direction = result["direction"]

                    assert all(
                        math.isfinite(v)
                        for v in direction
                    )

                    assert abs(
                        direction.length - 1.0
                    ) <= 1e-5

                    counts["direction_checks"] += 1

                    # Small tolerance for Blender's
                    # floating-point vector calculations.

                    assert result["angular_speed"] <= 120.5

                    maximum_speed = max(
                        maximum_speed,
                        result["angular_speed"]
                    )

                    counts["speed_checks"] += 1

                    if result["limited"]:
                        limited_frames += 1

                    if actor_id in previous:

                        raw_jump = math.degrees(
                            previous_raw[actor_id].angle(raw)
                        )

                        stabilized_jump = math.degrees(
                            previous[actor_id].angle(direction)
                        )

                        maximum_raw_jump = max(
                            maximum_raw_jump, raw_jump
                        )

                        maximum_stabilized_jump = max(
                            maximum_stabilized_jump,
                            stabilized_jump
                        )

                        assert stabilized_jump <= (
                            120.0 * dt + 0.01
                        )

                        counts["continuity_checks"] += 1

                    repeated = duplicate.update(
                        actor_id, raw, dt
                    )

                    assert (
                        repeated["direction"] - direction
                    ).length <= 1e-6

                    counts["deterministic_checks"] += 1

                    assert head.matrix_world == original

                    counts["protected_checks"] += 1

                    previous[actor_id] = direction.copy()

                    previous_raw[actor_id] = raw.copy()

            # Verify convergence after dialogue ends.

            for actor in actors:

                actor_id = actor["actor_id"]

                target = attention.evaluate(
                    actor_id, 12.0
                )["direction"]

                assert (
                    stabilizer.states[actor_id] - target
                ).length <= 1e-4

                counts["convergence_checks"] += 1

            # Test a complete 180-degree reversal.

            reversal = AttentionStabilizationEngine(120.0)

            reversal.update(
                "TEST", Vector((0, -1, 0)), dt
            )

            target = Vector((0, 1, 0))

            for _ in range(2 * fps):

                result = reversal.update(
                    "TEST", target, dt
                )

                assert result["angular_speed"] <= 120.5

                assert abs(
                    result["direction"].length - 1
                ) <= 1e-5

                counts["opposite_direction_checks"] += 1

            assert (
                reversal.states["TEST"] - target
            ).length <= 1e-4

            counts["convergence_checks"] += 1

            stabilizer.reset("A")

            assert "A" not in stabilizer.states
            assert "B" in stabilizer.states

            counts["reset_checks"] += 1

            stabilizer.reset()

            assert not stabilizer.states

            counts["reset_checks"] += 1

    invalid_tests = [
        lambda: AttentionStabilizationEngine(0),
        lambda: AttentionStabilizationEngine(-1),
        lambda: AttentionStabilizationEngine(float("nan")),
        lambda: stabilizer.update("A", (0, 0, 0), 0.1),
        lambda: stabilizer.update("A", (0, 1, 0), 0),
        lambda: stabilizer.update("A", (0, 1, 0), -1)
    ]

    for test in invalid_tests:

        try:
            test()

        except ValueError:
            counts["invalid_input_checks"] += 1

        else:
            raise AssertionError("Invalid input accepted")

    report = {
        "actors": len(actors),
        "fps_tested": [24, 30, 60],
        "durations_tested": [0.20, 0.35, 0.50],
        **counts,
        "total_checks": sum(counts.values()),
        "limited_frames": limited_frames,
        "maximum_raw_jump_degrees": maximum_raw_jump,
        "maximum_stabilized_jump_degrees":
            maximum_stabilized_jump,
        "maximum_angular_speed": maximum_speed,
        "angular_jump_reduction_percent": round(
            100 * (
                1 - maximum_stabilized_jump
                / maximum_raw_jump
            ), 4
        ),
        "failed": 0,
        "execution_time": round(
            time.perf_counter() - started, 4
        )
    }

    output = ROOT / "outputs" / "active_speaker"

    output.mkdir(parents=True, exist_ok=True)

    path = output / "attention_stabilization_report.json"

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("ANGULAR ATTENTION STABILIZATION SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper(), ":", value)

    print("REPORT:", path)
    print("TOONFORGE ATTENTION STABILIZATION SUCCESS")


if __name__ == "__main__":
    main()