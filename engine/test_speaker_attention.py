import json
import math
import time
from pathlib import Path

from active_speaker_engine import ActiveSpeakerEngine
from speaker_attention_engine import SpeakerAttentionEngine


def main():

    started = time.perf_counter()

    actors = ["A", "B", "C"]

    intervals = [
        ("A", 0.0, 2.0),
        ("B", 2.0, 4.0),
        ("C", 4.0, 6.0),
        ("A", 6.5, 8.0),
        ("B", 8.0, 8.1),
        ("C", 8.1, 10.0)
    ]

    timeline = [
        {
            "speaker": actor,
            "start": start,
            "end": end,
            "text": f"Dialogue from {actor}",
            "emotion": "neutral"
        }
        for actor, start, end in intervals
    ]

    speaker = ActiveSpeakerEngine(actors, timeline)

    counts = {
        "frame_checks": 0,
        "weight_checks": 0,
        "normalization_checks": 0,
        "self_target_checks": 0,
        "continuity_checks": 0,
        "deterministic_checks": 0,
        "convergence_checks": 0,
        "interruption_checks": 0
    }

    maximum_error = 0.0
    maximum_jump = 0.0

    for duration in (0.20, 0.35, 0.50):

        engine = SpeakerAttentionEngine(
            speaker,
            transition_duration=duration
        )

        for fps in (24, 30, 60):

            previous = {}

            for frame in range(11 * fps + 1):

                t = frame / fps

                counts["frame_checks"] += 1

                for actor in actors:

                    state = engine.evaluate(actor, t)

                    weights = state["attention_weights"]

                    for value in weights.values():

                        assert math.isfinite(value)
                        assert 0 <= value <= 1.000000001

                        counts["weight_checks"] += 1

                    error = abs(sum(weights.values()) - 1)

                    maximum_error = max(
                        maximum_error, error
                    )

                    assert error <= 1e-9

                    counts["normalization_checks"] += 1

                    assert weights[actor] == 0
                    assert state["dominant_target"] != actor

                    counts["self_target_checks"] += 1

                    assert state == engine.evaluate(actor, t)

                    counts["deterministic_checks"] += 1

                    if actor in previous:

                        jump = max(
                            abs(
                                weights[key]
                                - previous[actor][key]
                            )
                            for key in weights
                        )

                        maximum_jump = max(
                            maximum_jump, jump
                        )

                        assert jump <= (
                            1.5 / (duration * fps) + 1e-9
                        )

                        counts["continuity_checks"] += 1

                    previous[actor] = dict(weights)

        for t, target in (
            (1.0, "A"),
            (3.0, "B"),
            (5.0, "C"),
            (7.5, "A"),
            (9.5, "C"),
            (11.0, None)
        ):

            for actor in actors:

                state = engine.evaluate(actor, t)

                expected = (
                    None if actor == target else target
                )

                assert state["dominant_target"] == expected

                assert abs(
                    state["attention_weights"][expected] - 1
                ) <= 1e-9

                counts["convergence_checks"] += 1

        # Check continuity across interrupted transitions.

        for event in engine.transition.transitions:

            boundary = event["time"]

            if boundary == 0:
                continue

            before = engine.evaluate_weights(
                boundary - 1e-7
            )

            after = engine.evaluate_weights(boundary)

            for target in engine.targets:

                assert abs(
                    before[target] - after[target]
                ) <= 1e-5

                counts["interruption_checks"] += 1

    report = {
        "actors": len(actors),
        "fps_tested": [24, 30, 60],
        "durations_tested": [0.20, 0.35, 0.50],
        **counts,
        "total_checks": sum(counts.values()),
        "maximum_normalization_error": maximum_error,
        "maximum_frame_jump": maximum_jump,
        "failed": 0,
        "execution_time": round(
            time.perf_counter() - started, 4
        )
    }

    output = (
        Path(__file__).resolve().parent.parent
        / "outputs"
        / "active_speaker"
    )

    output.mkdir(parents=True, exist_ok=True)

    path = output / "speaker_attention_report.json"

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("CONTINUOUS SPEAKER ATTENTION SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper(), ":", value)

    print("REPORT:", path)
    print("TOONFORGE SPEAKER ATTENTION SUCCESS")


if __name__ == "__main__":
    main()