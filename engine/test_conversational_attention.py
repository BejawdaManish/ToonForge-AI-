import bpy
import math
import json
import time
import sys

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "engine"))

from conversational_attention_engine import (
    ConversationalAttentionEngine
)


def create_controller(name, location):

    obj = bpy.data.objects.new(name, None)

    bpy.context.scene.collection.objects.link(obj)

    obj.location = location

    return obj


def create_actor(actor_id, x, y):

    head = create_controller(
        f"{actor_id}_Head",
        (x, y, 2.5)
    )

    left = create_controller(
        f"{actor_id}_Left_Eye",
        (x - 0.25, y - 0.5, 3.0)
    )

    right = create_controller(
        f"{actor_id}_Right_Eye",
        (x + 0.25, y - 0.5, 3.0)
    )

    return {
        "actor_id": actor_id,
        "rig": {"head": head},
        "face": {
            "eyes": {
                "Left": {"controller": left},
                "Right": {"controller": right}
            }
        }
    }


def main():

    started = time.perf_counter()

    bpy.ops.wm.read_factory_settings(
        use_empty=True
    )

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
        "distance_checks": 0,
        "self_target_checks": 0,
        "normalization_checks": 0,
        "deterministic_checks": 0,
        "convergence_checks": 0,
        "protected_checks": 0,
        "fallback_frames": 0
    }

    maximum_direction_error = 0.0
    maximum_angular_jump = 0.0

    for duration in (0.20, 0.35, 0.50):

        engine = ConversationalAttentionEngine(
            actors, timeline, duration
        )

        for fps in (24, 30, 60):

            previous = {}

            for frame in range(11 * fps + 1):

                t = frame / fps

                counts["frame_checks"] += 1

                for actor in actors:

                    actor_id = actor["actor_id"]

                    head = actor["rig"]["head"]

                    original = head.matrix_world.copy()

                    state = engine.evaluate(
                        actor_id, t
                    )

                    direction = state["direction"]

                    assert all(
                        math.isfinite(v)
                        for v in direction
                    )

                    error = abs(direction.length - 1)

                    maximum_direction_error = max(
                        maximum_direction_error,
                        error
                    )

                    assert error <= 1e-5

                    counts["direction_checks"] += 1

                    distance = (
                        state["target"] - state["origin"]
                    ).length

                    assert abs(distance - 5.0) <= 1e-5

                    counts["distance_checks"] += 1

                    assert state["target_id"] != actor_id

                    counts["self_target_checks"] += 1

                    assert abs(
                        sum(state["attention_weights"].values()) - 1
                    ) <= 1e-9

                    counts["normalization_checks"] += 1

                    repeated = engine.evaluate(
                        actor_id, t
                    )

                    assert (
                        repeated["target"] - state["target"]
                    ).length <= 1e-6

                    counts["deterministic_checks"] += 1

                    if actor_id in previous:

                        angle = math.degrees(
                            direction.angle(
                                previous[actor_id]
                            )
                        )

                        maximum_angular_jump = max(
                            maximum_angular_jump,
                            angle
                        )

                    previous[actor_id] = direction.copy()

                    if state["fallback"]:
                        counts["fallback_frames"] += 1

                    assert head.matrix_world == original

                    counts["protected_checks"] += 1

        for t, target_id in [
            (1.0, "A"),
            (3.0, "B"),
            (5.0, "C"),
            (7.5, "A"),
            (9.5, "C"),
            (11.0, None)
        ]:

            for actor in actors:

                actor_id = actor["actor_id"]

                state = engine.evaluate(actor_id, t)

                if target_id is None or target_id == actor_id:

                    expected = (
                        engine.geometry.forward_target(actor_id)
                        - state["origin"]
                    ).normalized()

                else:

                    expected = (
                        engine.geometry.eye_center(target_id)
                        - state["origin"]
                    ).normalized()

                assert (
                    state["direction"] - expected
                ).length <= 1e-5

                counts["convergence_checks"] += 1

    report = {
        "actors": len(actors),
        "fps_tested": [24, 30, 60],
        "durations_tested": [0.20, 0.35, 0.50],
        **counts,
        "total_checks": sum(
            value for key, value in counts.items()
            if key != "fallback_frames"
        ),
        "maximum_direction_error": maximum_direction_error,
        "maximum_angular_jump_degrees": maximum_angular_jump,
        "failed": 0,
        "execution_time": round(
            time.perf_counter() - started, 4
        )
    }

    output = ROOT / "outputs" / "active_speaker"

    output.mkdir(parents=True, exist_ok=True)

    path = output / "conversational_attention_report.json"

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("WORLD SPACE ATTENTION SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper(), ":", value)

    print("REPORT:", path)
    print("TOONFORGE WORLD SPACE ATTENTION SUCCESS")


if __name__ == "__main__":
    main()