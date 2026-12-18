import sys
import math
import json
import time

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)

from personality_gesture_style_engine import (
    PersonalityGestureStyleEngine
)

start = time.perf_counter()

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

profiles = load_all_profiles()

assert len(profiles) == 11

styles = tuple(
    AsymmetricGestureEngine.STYLES
)

roles = ("speaker", "listener")

strengths = (
    0.0, 0.25, 0.50, 0.75, 1.0
)

counts = {
    "style_tests": 0,
    "weight_checks": 0,
    "neutral_checks": 0,
    "symmetry_checks": 0,
    "repeatability_checks": 0,
    "role_checks": 0,
    "transition_tests": 0,
    "transition_samples": 0,
    "transition_range_checks": 0,
    "interpolation_checks": 0,
    "endpoint_checks": 0,
    "disabled_checks": 0,
    "invalid_checks": 0
}

results = []

for character_id, profile in profiles.items():

    print("\nCHARACTER:", character_id)
    print("PERSONALITY:", profile.type)

    engine = PersonalityGestureStyleEngine(
        profile
    )

    for style in styles:

        for strength in strengths:

            speaker = engine.evaluate(
                style,
                "speaker",
                strength
            )

            listener = engine.evaluate(
                style,
                "listener",
                strength
            )

            for side in ("Left", "Right"):

                assert (
                    listener["effective_weights"][side]
                    <= speaker["effective_weights"][side]
                    + 1e-9
                )

                counts["role_checks"] += 1

            for role in roles:

                result = engine.evaluate(
                    style,
                    role,
                    strength
                )

                counts["style_tests"] += 1

                weights = result[
                    "effective_weights"
                ]

                for side in ("Left", "Right"):

                    value = weights[side]

                    assert math.isfinite(value)
                    assert 0.0 <= value <= 1.0

                    counts["weight_checks"] += 1

                    if strength == 0.0:

                        assert value == 0.0

                        counts["neutral_checks"] += 1

                if style in ("balanced", "subtle"):

                    assert abs(
                        weights["Left"]
                        - weights["Right"]
                    ) < 1e-9

                    counts["symmetry_checks"] += 1

                elif style == "right_only":

                    assert weights["Left"] == 0.0

                    counts["symmetry_checks"] += 1

                elif style == "left_only":

                    assert weights["Right"] == 0.0

                    counts["symmetry_checks"] += 1

                elif style == "right_dominant":

                    assert (
                        weights["Right"]
                        >= weights["Left"]
                    )

                    counts["symmetry_checks"] += 1

                elif style == "left_dominant":

                    assert (
                        weights["Left"]
                        >= weights["Right"]
                    )

                    counts["symmetry_checks"] += 1

                assert result == engine.evaluate(
                    style,
                    role,
                    strength
                )

                counts["repeatability_checks"] += 1


    for role in roles:

        for outgoing in styles:

            for incoming in styles:

                counts["transition_tests"] += 1

                a = engine.evaluate(
                    outgoing,
                    role
                )["effective_weights"]

                b = engine.evaluate(
                    incoming,
                    role
                )["effective_weights"]

                for sample in range(61):

                    p = sample / 60

                    weights = engine.blend(
                        outgoing,
                        incoming,
                        p,
                        role
                    )

                    counts["transition_samples"] += 1

                    for side in ("Left", "Right"):

                        value = weights[side]

                        assert math.isfinite(value)
                        assert -1e-9 <= value <= 1.0 + 1e-9

                        counts[
                            "transition_range_checks"
                        ] += 1

                        assert (
                            min(a[side], b[side]) - 1e-9
                            <= value
                            <= max(a[side], b[side]) + 1e-9
                        )

                        counts[
                            "interpolation_checks"
                        ] += 1

                        if sample == 0:

                            assert abs(
                                value - a[side]
                            ) < 1e-9

                            counts["endpoint_checks"] += 1

                        elif sample == 60:

                            assert abs(
                                value - b[side]
                            ) < 1e-9

                            counts["endpoint_checks"] += 1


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
            PersonalityGestureStyleEngine(
                disabled_profile
            )
        )

        for style in styles:

            result = disabled_engine.evaluate(
                style,
                role
            )

            for value in result[
                "effective_weights"
            ].values():

                assert value == 0.0

                counts["disabled_checks"] += 1


    results.append({
        "character": character_id,
        "personality": profile.type,
        "statistics": engine.statistics(),
        "styles": {
            style: engine.evaluate(style)
            for style in styles
        }
    })

    print(
        "SECONDARY ARM WEIGHT:",
        engine.secondary_weight
    )

    print("STATUS: PASSED")


invalid_tests = (
    lambda: engine.evaluate("unknown"),
    lambda: engine.evaluate("balanced", "unknown"),
    lambda: engine.evaluate(
        "balanced",
        strength=float("nan")
    ),
    lambda: engine.blend(
        "balanced",
        "subtle",
        float("inf")
    )
)

for test in invalid_tests:

    try:

        test()

    except ValueError:

        counts["invalid_checks"] += 1

    else:

        raise AssertionError(
            "Invalid input accepted"
        )


summary = {
    "characters": len(profiles),
    "passed": len(results),
    "failed": 0,
    "supported_personalities": 7,
    "supported_styles": len(styles),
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
    / "personality_gesture_style_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY GESTURE STYLE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE PERSONALITY GESTURE STYLE SUCCESS")
