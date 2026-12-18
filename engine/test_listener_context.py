import json
import math
import time

from pathlib import Path

from listener_context_engine import ListenerContextEngine

from universal_head_motion_library import (
    MOTIONS,
    evaluate_motion
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/listener_reactions"

OUTPUT.mkdir(parents=True, exist_ok=True)

started = time.perf_counter()

engine = ListenerContextEngine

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

context_checks = 0
emotion_checks = 0
strength_checks = 0
motion_checks = 0
deterministic_checks = 0
fallback_checks = 0
invalid_checks = 0

results = []

for context, dialogue in CASES.items():

    baseline = engine.evaluate(dialogue)

    assert baseline["speaker_context"] == context

    assert baseline["reaction_context"] == context

    context_checks += 1

    for emotion in sorted(engine.EMOTIONS):

        for strength in STRENGTHS:

            result = engine.evaluate(
                dialogue,
                emotion=emotion,
                strength=strength
            )

            assert result["role"] == "listener"

            assert result["speaker_context"] == context

            assert result["speaker_emotion"] == emotion

            emotion_checks += 1

            assert 0 <= result["strength"] <= 1

            full = engine.evaluate(
                dialogue,
                emotion=emotion,
                strength=1.0
            )

            assert abs(
                result["strength"]
                - full["strength"] * strength
            ) < 1e-9

            strength_checks += 1

            assert result["head_motion"] in MOTIONS

            for frame in range(60):

                rotation = evaluate_motion(
                    result["head_motion"],
                    frame / 30,
                    intensity=result["strength"]
                )

                assert len(rotation) == 3

                assert all(
                    math.isfinite(value)
                    for value in rotation
                )

                assert all(
                    abs(value) <= 25
                    for value in rotation
                )

                if strength == 0:

                    assert all(
                        value == 0
                        for value in rotation
                    )

                motion_checks += 1

            repeated = engine.evaluate(
                dialogue,
                emotion=emotion,
                strength=strength
            )

            assert repeated == result

            deterministic_checks += 1

    results.append(baseline)

    print(
        "CONTEXT PASSED:",
        context,
        "|",
        baseline["reaction"]
    )


FALLBACKS = {
    "happy": "listen_happy",
    "confused": "listen_confused",
    "surprised": "listen_surprised",
    "sad": "listen_sad",
    "angry": "listen_defensive",
    "neutral": "listen_neutral",
    "talking": "listen_neutral"
}

for emotion, expected in FALLBACKS.items():

    result = engine.evaluate(
        CASES["neutral"],
        emotion=emotion
    )

    assert result["head_motion"] == expected

    fallback_checks += 1

    print("EMOTION FALLBACK PASSED:", emotion)


INVALID_CASES = (
    lambda: engine.evaluate(None),
    lambda: engine.evaluate(123),
    lambda: engine.evaluate("Hello", emotion="invalid"),
    lambda: engine.evaluate("Hello", strength=float("nan")),
    lambda: engine.evaluate("Hello", strength=float("inf"))
)

for case in INVALID_CASES:

    try:
        case()

    except (TypeError, ValueError):

        invalid_checks += 1

    else:

        raise AssertionError("Invalid input accepted")


assert set(CASES) == set(engine.REACTIONS)

summary = {
    **engine.statistics(),
    "context_checks": context_checks,
    "emotion_checks": emotion_checks,
    "strength_checks": strength_checks,
    "motion_checks": motion_checks,
    "deterministic_checks": deterministic_checks,
    "fallback_checks": fallback_checks,
    "invalid_checks": invalid_checks,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "listener_context_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("LISTENER CONTEXT ENGINE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE LISTENER CONTEXT SUCCESS")