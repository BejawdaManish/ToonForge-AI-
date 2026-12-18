import json
import math
import time

from pathlib import Path

from personality_engine import load_all_profiles

from personality_listener_engine import (
    PersonalityListenerEngine
)

from listener_context_engine import (
    ListenerContextEngine
)

from universal_head_motion_library import (
    evaluate_motion
)


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/listener_reactions"

OUTPUT.mkdir(parents=True, exist_ok=True)

started = time.perf_counter()

profiles = load_all_profiles()

CASES = {
    "greeting": "Hello everyone!",
    "question": "How does this work?",
    "explanation": "Let me explain this.",
    "direction": "Look over there.",
    "agreement": "I agree with you.",
    "disagreement": "I disagree with you.",
    "uncertainty": "I am not sure.",
    "excitement": "This is amazing!",
    "surprise": "I can't believe it!",
    "emphasis": "This is very important.",
    "apology": "I am sorry.",
    "gratitude": "Thank you.",
    "farewell": "See you tomorrow.",
    "neutral": "The computer is on the table."
}

STRENGTHS = (
    0.0,
    0.25,
    0.50,
    0.75,
    1.0
)

reaction_checks = 0
channel_checks = 0
motion_checks = 0
deterministic_checks = 0
feature_checks = 0

results = []

for character, profile in profiles.items():

    engine = PersonalityListenerEngine(profile)

    print("\nCHARACTER:", character)

    print("PERSONALITY:", profile.type)

    for context, dialogue in CASES.items():

        for emotion in sorted(
            ListenerContextEngine.EMOTIONS
        ):

            for strength in STRENGTHS:

                result = engine.evaluate(
                    dialogue,
                    emotion,
                    strength
                )

                assert result["speaker_context"] == context

                assert result["personality"] == profile.type

                assert result["motion_speed"] == (
                    profile.motion_speed
                )

                reaction_checks += 1

                channels = (
                    "reaction_strength",
                    "head_strength",
                    "facial_strength",
                    "gesture_strength"
                )

                for channel in channels:

                    value = result[channel]

                    assert math.isfinite(value)

                    assert 0.0 <= value <= 1.0

                    if strength == 0:

                        assert value == 0.0

                    channel_checks += 1

                expected = (
                    result["strength"]
                    * profile.reaction_intensity
                    if profile.enabled("listener_reactions")
                    else 0.0
                )

                assert abs(
                    result["reaction_strength"]
                    - expected
                ) < 1e-9

                for feature, channel, multiplier in (
                    (
                        "head_motion",
                        "head_strength",
                        profile.head_motion_intensity
                    ),
                    (
                        "facial_expressions",
                        "facial_strength",
                        profile.facial_intensity
                    ),
                    (
                        "gestures",
                        "gesture_strength",
                        profile.gesture_intensity * 0.35
                    )
                ):

                    expected_channel = (
                        expected * multiplier
                        if profile.enabled(feature)
                        else 0.0
                    )

                    assert abs(
                        result[channel] - expected_channel
                    ) < 1e-9

                    feature_checks += 1

                for frame in range(60):

                    rotation = evaluate_motion(
                        result["head_motion"],
                        frame / 30 * result["motion_speed"],
                        intensity=result["head_strength"]
                    )

                    assert all(
                        math.isfinite(v)
                        for v in rotation
                    )

                    assert all(
                        abs(v) <= 25
                        for v in rotation
                    )

                    motion_checks += 1

                assert result == engine.evaluate(
                    dialogue,
                    emotion,
                    strength
                )

                deterministic_checks += 1

    results.append({
        "character": character,
        "personality": profile.type,
        "sample": engine.evaluate(
            "This is amazing!",
            "happy"
        ),
        "status": "passed"
    })

    print("STATUS: PASSED")


summary = {
    "total_characters": len(profiles),
    "personality_types": len({
        p.type for p in profiles.values()
    }),
    "passed_characters": len(results),
    "reaction_checks": reaction_checks,
    "channel_checks": channel_checks,
    "motion_checks": motion_checks,
    "deterministic_checks": deterministic_checks,
    "feature_checks": feature_checks,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "personality_listener_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY LISTENER ENGINE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE PERSONALITY LISTENER SUCCESS")
