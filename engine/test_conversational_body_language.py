import sys
import math
import json
import time

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from conversational_body_language_engine import (
    ConversationalBodyLanguageEngine
)

from torso_motion_engine import (
    TorsoMotionEngine
)

start = time.perf_counter()

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

profiles = load_all_profiles()

assert len(profiles) == 11

DIALOGUES = {
    "greeting": "Hello everyone!",
    "farewell": "See you tomorrow.",
    "question": "What are you doing?",
    "explanation": "Let me explain.",
    "direction": "Look over there.",
    "agreement": "I agree.",
    "disagreement": "I disagree.",
    "uncertainty": "I'm not sure.",
    "excitement": "This is amazing!",
    "surprise": "I can't believe it!",
    "emphasis": "This is very important.",
    "apology": "I'm sorry.",
    "gratitude": "Thank you.",
    "neutral": "I went to college."
}

roles = ("speaker", "listener")

durations = (0.8, 1.5, 3.0)

strengths = (0.0, 0.5, 1.0)

channels = (
    "gesture_strength",
    "torso_strength",
    "weight_shift_strength"
)

counts = {
    "conversation_tests": 0,
    "pose_samples": 0,
    "context_checks": 0,
    "motion_checks": 0,
    "strength_checks": 0,
    "delay_checks": 0,
    "neutral_checks": 0,
    "endpoint_checks": 0,
    "repeatability_checks": 0,
    "completion_checks": 0,
    "disabled_checks": 0,
    "mapping_checks": 0,
    "invalid_checks": 0
}

results = []

for character_id, profile in profiles.items():

    print("\nCHARACTER:", character_id)
    print("PERSONALITY:", profile.type)

    engine = ConversationalBodyLanguageEngine(
        profile
    )

    for mapping in (
        engine.SPEAKER_MOTIONS,
        engine.LISTENER_MOTIONS
    ):

        assert len(mapping) == 15

        for motion in mapping.values():

            assert motion in TorsoMotionEngine.MOTIONS

            counts["mapping_checks"] += 1


    for context, dialogue in DIALOGUES.items():

        for role in roles:

            for base_duration in durations:

                for strength in strengths:

                    counts["conversation_tests"] += 1

                    initial = engine.evaluate(
                        dialogue,
                        0.0,
                        role,
                        base_duration,
                        strength
                    )

                    delay = initial["reaction_delay"]

                    duration = initial["duration"]

                    end_time = delay + duration

                    if role == "speaker":

                        assert delay == 0.0

                    else:

                        assert 0.0 < delay <= (
                            duration * 0.25
                        )

                    counts["delay_checks"] += 1

                    for sample in range(61):

                        t = end_time * sample / 60

                        if sample == 60:

                            t = end_time

                        result = engine.evaluate(
                            dialogue,
                            t,
                            role,
                            base_duration,
                            strength
                        )

                        counts["pose_samples"] += 1

                        assert (
                            result["dialogue_context"]
                            == context
                        )

                        assert result[
                            "gesture_context"
                        ] == (
                            context
                            if role == "speaker"
                            else "listening"
                        )

                        counts["context_checks"] += 2

                        expected_motion = (
                            engine.SPEAKER_MOTIONS[context]
                            if role == "speaker"
                            else engine.LISTENER_MOTIONS[context]
                        )

                        assert (
                            result["motion"]
                            == expected_motion
                        )

                        counts["motion_checks"] += 1

                        for channel in channels:

                            value = result[channel]

                            assert math.isfinite(value)

                            assert (
                                0.0
                                <= value
                                <= 1.0 + 1e-9
                            )

                            counts["strength_checks"] += 1

                            if strength == 0.0 or t < delay:

                                assert value == 0.0

                                counts["neutral_checks"] += 1

                            if sample in (0, 60):

                                assert abs(value) < 1e-9

                                counts["endpoint_checks"] += 1

                        assert result == engine.evaluate(
                            dialogue,
                            t,
                            role,
                            base_duration,
                            strength
                        )

                        counts["repeatability_checks"] += 1

                    completed = engine.evaluate(
                        dialogue,
                        end_time + 0.1,
                        role,
                        base_duration,
                        strength
                    )

                    assert completed["completed"]
                    assert not completed["active"]

                    counts["completion_checks"] += 2

        print("CONTEXT PASSED:", context)


    for gestures, reactions, role in (
        (False, True, "speaker"),
        (False, True, "listener"),
        (True, False, "listener")
    ):

        disabled_profile = SimpleNamespace(
            type=profile.type,
            motion_speed=profile.motion_speed,
            enabled=lambda feature: {
                "gestures": gestures,
                "listener_reactions": reactions
            }.get(feature, True)
        )

        disabled_engine = (
            ConversationalBodyLanguageEngine(
                disabled_profile
            )
        )

        for dialogue in DIALOGUES.values():

            result = disabled_engine.evaluate(
                dialogue,
                0.75,
                role
            )

            for channel in channels:

                assert result[channel] == 0.0

                counts["disabled_checks"] += 1


    results.append({
        "character": character_id,
        "personality": profile.type,
        "statistics": engine.statistics(),
        "status": "passed"
    })

    print("CHARACTER PASSED:", character_id)


invalid_tests = (
    lambda: engine.evaluate("Hello", -1),
    lambda: engine.evaluate("Hello", float("nan")),
    lambda: engine.evaluate("Hello", float("inf")),
    lambda: engine.evaluate("Hello", 0.5, "unknown"),
    lambda: engine.evaluate("Hello", 0.5, base_duration=0),
    lambda: engine.evaluate("Hello", 0.5, strength=float("nan"))
)

for test in invalid_tests:

    try:

        test()

    except ValueError:

        counts["invalid_checks"] += 1

    else:

        raise AssertionError(
            "Invalid conversation input accepted"
        )


summary = {
    "characters": len(profiles),
    "passed": len(results),
    "failed": 0,
    "supported_personalities": 7,
    "supported_context_mappings": 15,
    "tested_dialogue_contexts": len(DIALOGUES),
    "supported_roles": len(roles),
    **counts,
    "total_counted_checks": sum(counts.values()),
    "execution_time": round(
        time.perf_counter() - start,
        3
    )
}

path = (
    OUTPUT
    / "conversational_body_language_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("CONVERSATIONAL BODY LANGUAGE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE CONVERSATIONAL BODY LANGUAGE SUCCESS")
