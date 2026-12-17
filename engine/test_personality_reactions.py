import sys
import math
import json
import time
import copy

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from personality_reaction_engine import (
    PersonalityReactionEngine
)

OUTPUT = ROOT / "outputs/personality_animation"

FPS = 30
FRAMES = 540
TOLERANCE = 0.0001

EMOTIONS = [
    "happy",
    "confused",
    "angry",
    "surprised",
    "sad",
    "neutral"
]

STORY = {
    "dialogue": [
        {
            "speaker": "A" if i % 2 == 0 else "B",
            "emotion": emotion
        }
        for i, emotion in enumerate(EMOTIONS)
    ]
}

TIMELINE = [
    {
        "speaker": line["speaker"],
        "emotion": line["emotion"],
        "start": i * 3.0,
        "end": i * 3.0 + 2.5
    }
    for i, line in enumerate(STORY["dialogue"])
]


def test_profile(profile, speaker, enabled):

    profile = copy.deepcopy(profile)

    profile.animation["listener_reactions"] = enabled

    engine = PersonalityReactionEngine(
        profile,
        speaker,
        STORY,
        TIMELINE
    )

    counts = {
        "speaker": 0,
        "listener": 0,
        "idle": 0
    }

    maximum_reaction = 0.0

    for frame in range(FRAMES):

        t = frame / FPS

        state = engine.evaluate(t)

        role = state["role"]
        weight = state["weight"]

        counts[role] += 1

        if not math.isfinite(weight):

            raise RuntimeError("Non-finite reaction weight")

        if not 0.0 <= weight <= 1.0:

            raise RuntimeError("Invalid reaction weight")

        if state["local_time"] < 0:

            raise RuntimeError("Invalid local motion time")

        active = next(
            (
                line for line in TIMELINE
                if line["start"] <= t < line["end"]
            ),
            None
        )

        if active and active["speaker"] == speaker:

            expected_role = "speaker"

        elif active and enabled:

            start = (
                active["start"]
                + engine.reaction_delay
            )

            end = min(
                active["end"],
                start + engine.reaction_duration
            )

            expected_role = (
                "listener"
                if start <= t < end
                else "idle"
            )

        else:

            expected_role = "idle"

        if role != expected_role:

            raise RuntimeError(
                f"Role mismatch at frame {frame}"
            )

        if role == "listener":

            if weight > (
                profile.reaction_intensity
                + TOLERANCE
            ):

                raise RuntimeError(
                    "Reaction intensity exceeded"
                )

            maximum_reaction = max(
                maximum_reaction,
                weight
            )

        if role == "idle" and weight != 0.0:

            raise RuntimeError(
                "Idle reaction weight is not zero"
            )

    if counts["speaker"] == 0:

        raise RuntimeError("Speaker animation missing")

    if enabled:

        if counts["listener"] == 0:

            raise RuntimeError("Listener reaction missing")

        if abs(
            maximum_reaction
            - profile.reaction_intensity
        ) > TOLERANCE:

            raise RuntimeError(
                "Configured reaction intensity not reached"
            )

    elif counts["listener"] != 0:

        raise RuntimeError(
            "Disabled listener reaction detected"
        )

    return {
        "character": profile.character_id,
        "speaker": speaker,
        "reactions_enabled": enabled,
        "frames": FRAMES,
        "speaker_frames": counts["speaker"],
        "listener_frames": counts["listener"],
        "idle_frames": counts["idle"],
        "maximum_reaction": maximum_reaction,
        "settings": engine.statistics(),
        "status": "passed"
    }


def main():

    started = time.perf_counter()

    profiles = load_all_profiles()

    results = []

    for profile in profiles.values():

        for speaker in ("A", "B"):

            for enabled in (True, False):

                try:

                    result = test_profile(
                        profile,
                        speaker,
                        enabled
                    )

                except Exception as error:

                    result = {
                        "character": profile.character_id,
                        "speaker": speaker,
                        "reactions_enabled": enabled,
                        "status": "failed",
                        "error": str(error)
                    }

                results.append(result)

                print(
                    profile.character_id,
                    "|",
                    speaker,
                    "|",
                    "ENABLED" if enabled else "DISABLED",
                    "|",
                    result["status"].upper()
                )

                if result["status"] == "failed":

                    print("ERROR:", result["error"])

    passed = [
        r for r in results
        if r["status"] == "passed"
    ]

    failed = len(results) - len(passed)

    OUTPUT.mkdir(parents=True, exist_ok=True)

    report = OUTPUT / "reaction_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("PERSONALITY REACTION SUMMARY")

    print("=" * 60)

    print("CHARACTERS:", len(profiles))

    print("TOTAL TESTS:", len(results))

    print("PASSED:", len(passed))

    print("FAILED:", failed)

    for key in (
        "frames",
        "speaker_frames",
        "listener_frames",
        "idle_frames"
    ):

        print(
            key.upper(),
            sum(r.get(key, 0) for r in passed)
        )

    print(
        "EXECUTION TIME:",
        round(time.perf_counter() - started, 3)
    )

    print("REPORT:", report)

    if failed:

        raise RuntimeError(
            "Personality reaction compatibility failed"
        )

    print("TOONFORGE PERSONALITY REACTION SUCCESS")


if __name__ == "__main__":

    main()
