
import json
import math

from pathlib import Path

from personality_gaze_engine import (
    PersonalityGazeEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/gaze"

CHARACTERS = {
    "athlete_01": "energetic",
    "businessman_01": "confident",
    "college_student_01": "friendly",
    "developer_01": "intelligent",
    "doctor_01": "calm",
    "gamer_01": "energetic",
    "scientist_01": "intelligent",
    "student_01": "friendly",
    "tall_student_01": "friendly",
    "teacher_01": "strict",
    "traveller_01": "adventurous"
}

ROLES = [
    "speaker",
    "listener",
    "idle"
]

EMOTIONS = [
    "neutral",
    "happy",
    "angry",
    "confused",
    "surprised",
    "sad"
]

FPS = 30
FRAMES = 1800


def test_character(name, personality):

    engine = PersonalityGazeEngine(
        personality
    )

    checks = 0
    deterministic_checks = 0
    continuity_checks = 0
    contact_checks = 0
    look_away_frames = 0

    for role in ROLES:

        for emotion in EMOTIONS:

            previous = None
            away_count = 0

            for frame in range(FRAMES):

                time = frame / FPS

                state = engine.evaluate(
                    time, role, emotion
                )

                assert state == engine.evaluate(
                    time, role, emotion
                )

                deterministic_checks += 1

                assert (
                    0 <= state["contact_weight"] <= 1
                )

                assert (
                    0 <= state["look_away_weight"] <= 1
                )

                assert abs(
                    state["contact_weight"]
                    + state["look_away_weight"]
                    - 1.0
                ) < 0.000001

                assert abs(
                    state["yaw_offset"]
                ) <= engine.profile["yaw"]

                assert abs(
                    state["pitch_offset"]
                ) <= engine.profile["pitch"]

                assert all(
                    math.isfinite(state[key])
                    for key in (
                        "yaw_offset",
                        "pitch_offset",
                        "period"
                    )
                )

                if previous is not None:

                    difference = abs(
                        state["yaw_offset"]
                        - previous["yaw_offset"]
                    )

                    assert difference <= 6.0

                    continuity_checks += 1

                if state["looking_away"]:

                    look_away_frames += 1
                    away_count += 1

                previous = state
                checks += 1

            actual_contact = (
                1.0 - away_count / FRAMES
            )

            expected_contact = (
                state["contact_ratio"]
            )

            tolerance = (
                state["period"] / (FRAMES / FPS)
                + 0.03
            )

            assert abs(
                actual_contact - expected_contact
            ) <= tolerance

            contact_checks += 1

    print("CHARACTER:", name)
    print("PERSONALITY:", personality)
    print("FRAME CHECKS:", checks)
    print("DETERMINISTIC BEHAVIOUR: PASSED")
    print("GAZE CONTINUITY: PASSED")
    print("CONTACT RATIO: PASSED")
    print("PERSONALITY GAZE: PASSED")

    return {
        "character": name,
        "personality": personality,
        "frame_checks": checks,
        "deterministic_checks":
            deterministic_checks,
        "continuity_checks":
            continuity_checks,
        "contact_checks": contact_checks,
        "look_away_frames": look_away_frames
    }


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    results = []
    failures = []

    for name, personality in CHARACTERS.items():

        print("\n" + "=" * 60)

        try:

            results.append(
                test_character(
                    name, personality
                )
            )

        except Exception as error:

            failures.append({
                "character": name,
                "error": repr(error)
            })

            print("FAILED:", name, repr(error))

    summary = {
        "characters": len(CHARACTERS),
        "personalities": len(
            set(CHARACTERS.values())
        ),
        "passed": len(results),
        "failed": len(failures)
    }

    for key in (
        "frame_checks",
        "deterministic_checks",
        "continuity_checks",
        "contact_checks",
        "look_away_frames"
    ):

        summary[key] = sum(
            result[key]
            for result in results
        )

    summary["results"] = results
    summary["failures"] = failures

    report = (
        OUTPUT
        / "personality_gaze_report.json"
    )

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("PERSONALITY GAZE SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key not in (
            "results", "failures"
        ):

            print(key.upper(), ":", value)

    print("REPORT:", report)

    if failures:

        raise RuntimeError(
            "Personality gaze validation failed"
        )

    print("TOONFORGE PERSONALITY GAZE SUCCESS")


if __name__ == "__main__":

    main()
