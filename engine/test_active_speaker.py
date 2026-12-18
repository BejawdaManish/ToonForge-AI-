import json
import time
from pathlib import Path

from active_speaker_engine import ActiveSpeakerEngine


def main():

    started = time.perf_counter()

    actors = ["A", "B", "C"]

    timeline = [
        {
            "speaker": "A",
            "start": 0.0,
            "end": 2.0,
            "text": "Welcome to ToonForge AI.",
            "emotion": "happy"
        },
        {
            "speaker": "B",
            "start": 2.5,
            "end": 4.5,
            "text": "How does it work?",
            "emotion": "confused"
        },
        {
            "speaker": "C",
            "start": 4.0,
            "end": 6.0,
            "text": "Let me explain.",
            "emotion": "neutral"
        }
    ]

    engine = ActiveSpeakerEngine(actors, timeline)

    counts = {
        "frame_checks": 0,
        "role_checks": 0,
        "attention_checks": 0,
        "dialogue_checks": 0,
        "overlap_checks": 0,
        "deterministic_checks": 0,
        "boundary_checks": 0,
        "invalid_input_checks": 0
    }

    for fps in (24, 30, 60):

        for frame in range(7 * fps + 1):

            t = frame / fps

            expected = [
                line for line in timeline
                if line["start"] <= t < line["end"]
            ]

            speakers = tuple(dict.fromkeys(
                line["speaker"] for line in expected
            ))

            primary = speakers[0] if speakers else None

            state = engine.evaluate(t)

            assert state["active_speaker"] == primary
            assert state["active_speakers"] == speakers
            assert state["conversation_active"] == bool(expected)

            counts["frame_checks"] += 1

            assert state["overlapping_dialogue"] == (
                len(expected) > 1
            )

            assert state["simultaneous_speakers"] == (
                len(speakers) > 1
            )

            counts["overlap_checks"] += 1

            assert state == engine.evaluate(t)

            counts["deterministic_checks"] += 1

            for actor in actors:

                result = engine.evaluate_actor(actor, t)

                if actor in speakers:
                    role = "speaker"
                elif speakers:
                    role = "listener"
                else:
                    role = "idle"

                assert result["role"] == role
                assert state["roles"][actor] == role

                counts["role_checks"] += 1

                target = primary if role == "listener" else None

                assert result["attention_target"] == target
                assert result["attention_target"] != actor

                counts["attention_checks"] += 1

                if role == "speaker":

                    line = next(
                        item for item in expected
                        if item["speaker"] == actor
                    )

                else:
                    line = expected[0] if expected else None

                if line:

                    assert result["dialogue"] == line["text"]
                    assert result["emotion"] == line["emotion"]

                    assert 0 <= result["local_time"] < result["duration"]

                else:

                    assert result["dialogue"] == ""
                    assert result["local_time"] == 0

                counts["dialogue_checks"] += 1

    boundaries = [
        (0.0, ("A",)),
        (2.0, ()),
        (2.5, ("B",)),
        (4.0, ("B", "C")),
        (4.5, ("C",)),
        (6.0, ())
    ]

    for t, expected in boundaries:

        assert engine.evaluate(t)["active_speakers"] == expected

        counts["boundary_checks"] += 1

    invalid_tests = [
        lambda: engine.evaluate(-1),
        lambda: engine.evaluate(float("nan")),
        lambda: engine.evaluate(float("inf")),
        lambda: engine.evaluate_actor("UNKNOWN", 1),
        lambda: ActiveSpeakerEngine(["A", "A"], timeline),
        lambda: ActiveSpeakerEngine(["A"], timeline),
        lambda: ActiveSpeakerEngine(
            actors,
            [{**timeline[0], "speaker": "UNKNOWN"}]
        ),
        lambda: ActiveSpeakerEngine(
            actors,
            [{**timeline[0], "end": -1}]
        ),
        lambda: ActiveSpeakerEngine(
            actors,
            [{**timeline[0], "text": ""}]
        )
    ]

    for test in invalid_tests:

        try:
            test()

        except ValueError:
            counts["invalid_input_checks"] += 1

        else:
            raise AssertionError("Invalid input accepted")

    empty = ActiveSpeakerEngine(actors, [])

    assert empty.evaluate(0)["active_speaker"] is None

    assert all(
        role == "idle"
        for role in empty.evaluate(0)["roles"].values()
    )

    counts["boundary_checks"] += 1

    report = {
        "actors": len(actors),
        "fps_tested": [24, 30, 60],
        **counts,
        "total_checks": sum(counts.values()),
        "failed": 0,
        "execution_time": round(
            time.perf_counter() - started, 4
        )
    }

    root = Path(__file__).resolve().parent.parent

    output = root / "outputs" / "active_speaker"

    output.mkdir(parents=True, exist_ok=True)

    path = output / "active_speaker_report.json"

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("ACTIVE SPEAKER DETECTION SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper(), ":", value)

    print("REPORT:", path)
    print("TOONFORGE ACTIVE SPEAKER DETECTION SUCCESS")


if __name__ == "__main__":
    main()