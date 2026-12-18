import json
import math
import time

from pathlib import Path

from dialogue_context_engine import (
    DialogueContextEngine
)

from context_gesture_mapping_engine import (
    ContextGestureMappingEngine
)

from torso_motion_engine import (
    TorsoMotionEngine
)

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

start = time.perf_counter()

engine = ContextGestureMappingEngine

TOLERANCE = 1e-9

EXISTING_GESTURES = {
    "talking",
    "happy",
    "angry",
    "sad",
    "confused",
    "surprised",
    "idle",
    "listen_neutral",
    "listen_happy",
    "listen_confused",
    "listen_surprised",
    "listen_defensive",
    "listen_sad"
}

assert set(engine.MAPPINGS) == set(
    DialogueContextEngine.CONTEXTS
)

mapping_tests = 0
fallback_checks = 0
dedicated_checks = 0
strength_checks = 0
style_checks = 0
duration_checks = 0
side_checks = 0
repeatability_checks = 0
dialogue_checks = 0
listener_checks = 0
invalid_checks = 0

results = []

for context, config in engine.MAPPINGS.items():

    gesture, fallback, style, strength, duration = config

    assert fallback in EXISTING_GESTURES

    assert fallback in TorsoMotionEngine.MOTIONS

    for multiplier in (
        -1.0,
        0.0,
        0.25,
        0.5,
        0.75,
        1.0,
        1.5,
        2.0
    ):

        for side in ("left", "right"):

            for available in (
                set(),
                {gesture}
            ):

                result = engine.resolve(
                    context,
                    strength_multiplier=multiplier,
                    preferred_side=side,
                    available_gestures=available
                )

                mapping_tests += 1

                assert result["context"] == context

                assert (
                    result["requested_gesture"]
                    == gesture
                )

                if gesture in available:

                    assert not result["using_fallback"]

                    assert (
                        result["selected_gesture"]
                        == gesture
                    )

                    dedicated_checks += 1

                else:

                    assert result["using_fallback"]

                    assert (
                        result["selected_gesture"]
                        == fallback
                    )

                    fallback_checks += 1

                expected_strength = max(
                    0.0,
                    min(
                        1.0,
                        strength * multiplier
                    )
                )

                assert math.isfinite(
                    result["strength"]
                )

                assert 0 <= result["strength"] <= 1

                assert abs(
                    result["strength"]
                    - expected_strength
                ) <= TOLERANCE

                strength_checks += 3

                assert (
                    result["style"]
                    in AsymmetricGestureEngine.STYLES
                )

                style_checks += 1

                assert (
                    result["preferred_duration"] > 0
                )

                assert (
                    result["preferred_duration"]
                    == duration
                )

                duration_checks += 2

                expected_style = style

                if side == "left":

                    expected_style = {
                        "right_dominant":
                            "left_dominant",
                        "right_only":
                            "left_only",
                        "left_dominant":
                            "right_dominant",
                        "left_only":
                            "right_only"
                    }.get(style, style)

                assert (
                    result["style"]
                    == expected_style
                )

                assert (
                    result["preferred_side"]
                    == side
                )

                side_checks += 2

                repeated = engine.resolve(
                    context,
                    strength_multiplier=multiplier,
                    preferred_side=side,
                    available_gestures=available
                )

                assert repeated == result

                repeatability_checks += 1

    results.append(
        engine.resolve(context)
    )

    print("MAPPING PASSED:", context)


DIALOGUES = [
    ("Hello everyone!", "greeting"),
    ("See you tomorrow.", "farewell"),
    ("What are you doing?", "question"),
    ("Let me explain.", "explanation"),
    ("Look over there.", "direction"),
    ("I agree with you.", "agreement"),
    ("I disagree with you.", "disagreement"),
    ("I'm not sure.", "uncertainty"),
    ("This is amazing!", "excitement"),
    ("I can't believe it!", "surprise"),
    ("This is very important.", "emphasis"),
    ("I'm sorry.", "apology"),
    ("Thank you.", "gratitude"),
    ("I went to college.", "neutral"),
    ("Namaste dosto!", "greeting"),
    ("Pata nahi.", "uncertainty"),
    ("Idhar dekho.", "direction"),
    ("Bahut badhiya!", "excitement"),
    ("Shukriya.", "gratitude"),
    ("", "neutral")
]

for text, expected in DIALOGUES:

    result = engine.from_dialogue(text)

    assert result["context"] == expected

    assert (
        result["selected_gesture"]
        == engine.MAPPINGS[expected][1]
    )

    assert result["role"] == "speaker"

    dialogue_checks += 3

    listener = engine.from_dialogue(
        text,
        role="listener"
    )

    assert listener["context"] == "listening"

    assert (
        listener["selected_gesture"]
        == "listen_neutral"
    )

    assert listener["role"] == "listener"

    listener_checks += 3


INVALID_CASES = [
    lambda: engine.resolve("invalid"),

    lambda: engine.resolve(
        "neutral",
        preferred_side="invalid"
    ),

    lambda: engine.resolve(
        "neutral",
        strength_multiplier=float("nan")
    ),

    lambda: engine.resolve(
        "neutral",
        strength_multiplier=float("inf")
    ),

    lambda: engine.from_dialogue(None),

    lambda: engine.from_dialogue(
        "Hello",
        role="invalid"
    )
]

for case in INVALID_CASES:

    try:
        case()

    except (ValueError, TypeError):

        invalid_checks += 1

    else:

        raise AssertionError(
            "Invalid input accepted"
        )


summary = {
    **engine.statistics(),

    "mapping_tests": mapping_tests,
    "fallback_checks": fallback_checks,
    "dedicated_checks": dedicated_checks,
    "strength_checks": strength_checks,
    "style_checks": style_checks,
    "duration_checks": duration_checks,
    "side_checks": side_checks,
    "repeatability_checks": repeatability_checks,
    "dialogue_checks": dialogue_checks,
    "listener_checks": listener_checks,
    "invalid_input_checks": invalid_checks,

    "total_counted_checks": (
        fallback_checks
        + dedicated_checks
        + strength_checks
        + style_checks
        + duration_checks
        + side_checks
        + repeatability_checks
        + dialogue_checks
        + listener_checks
        + invalid_checks
    ),

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "context_gesture_mapping_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("CONTEXT GESTURE MAPPING SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE CONTEXT GESTURE MAPPING SUCCESS")
