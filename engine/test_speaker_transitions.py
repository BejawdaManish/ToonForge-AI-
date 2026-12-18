import json
import math
import time
from pathlib import Path

from active_speaker_engine import ActiveSpeakerEngine
from speaker_transition_engine import SpeakerTransitionEngine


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
        "speaker_checks": 0,
        "weight_checks": 0,
        "progress_checks": 0,
        "deterministic_checks": 0,
        "continuity_checks": 0,
        "boundary_checks": 0,
        "convergence_checks": 0,
        "interruption_checks": 0,
        "invalid_input_checks": 0
    }

    durations = (0.20, 0.35, 0.50)

    for duration in durations:

        engine = SpeakerTransitionEngine(
            speaker,
            transition_duration=duration
        )

        stats = engine.statistics()

        assert stats["total_transitions"] == 8
        assert stats["speaker_switches"] == 4
        assert stats["conversation_starts"] == 2
        assert stats["conversation_stops"] == 2

        for fps in (24, 30, 60):

            previous = None

            for frame in range(11 * fps + 1):

                t = frame / fps

                state = engine.evaluate(t)
                expected = speaker.evaluate(t)

                counts["frame_checks"] += 1

                assert state["current_speaker"] == (
                    expected["active_speaker"]
                )

                assert state["roles"] == expected["roles"]

                counts["speaker_checks"] += 1

                weight = state["transition_weight"]
                progress = state["transition_progress"]

                assert math.isfinite(weight)
                assert 0 <= weight <= 1

                counts["weight_checks"] += 1

                assert 0 <= progress <= 1

                assert abs(
                    weight - progress**2 * (3 - 2 * progress)
                ) <= 1e-9

                assert state["transition_active"] == (
                    progress < 1
                )

                counts["progress_checks"] += 1

                assert state == engine.evaluate(t)

                counts["deterministic_checks"] += 1

                if previous is not None:

                    same_transition = (
                        previous["current_speaker"]
                        == state["current_speaker"]
                        and previous["previous_speaker"]
                        == state["previous_speaker"]
                    )

                    if same_transition:

                        assert weight >= (
                            previous["transition_weight"] - 1e-9
                        )

                        maximum_change = (
                            1.5 / (duration * fps)
                        )

                        assert abs(
                            weight - previous["transition_weight"]
                        ) <= maximum_change + 1e-9

                        counts["continuity_checks"] += 1

                previous = state

        for event in engine.transitions:

            state = engine.evaluate(event["time"])

            assert state["transition_progress"] == 0
            assert state["transition_weight"] == 0

            assert state["current_speaker"] == (
                event["current_speaker"]
            )

            counts["boundary_checks"] += 1

        for t in (1.0, 3.0, 5.0, 7.5, 9.5, 11.0):

            state = engine.evaluate(t)

            assert state["transition_weight"] == 1
            assert not state["transition_active"]

            counts["convergence_checks"] += 1

        before = engine.evaluate(8.05)
        after = engine.evaluate(8.1)

        assert before["current_speaker"] == "B"
        assert before["transition_active"]

        assert after["previous_speaker"] == "B"
        assert after["current_speaker"] == "C"
        assert after["transition_progress"] == 0

        counts["interruption_checks"] += 1

    for duration in (
        0, -1, float("nan"), float("inf")
    ):

        try:
            SpeakerTransitionEngine(speaker, duration)

        except ValueError:
            counts["invalid_input_checks"] += 1

        else:
            raise AssertionError("Invalid duration accepted")

    report = {
        "actors": len(actors),
        "fps_tested": [24, 30, 60],
        "durations_tested": list(durations),
        **counts,
        "total_checks": sum(counts.values()),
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

    path = output / "speaker_transition_report.json"

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("SPEAKER TRANSITION SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper(), ":", value)

    print("REPORT:", path)
    print("TOONFORGE SPEAKER TRANSITION SUCCESS")


if __name__ == "__main__":
    main()