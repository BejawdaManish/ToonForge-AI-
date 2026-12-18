import sys
import math
import json
import time

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from personality_body_language_engine import (
    PersonalityBodyLanguageEngine
)

start = time.perf_counter()

profiles = load_all_profiles()

assert len(profiles) == 11

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

strengths = [
    -1.0,
    0.0,
    0.25,
    0.50,
    0.75,
    1.0,
    2.0
]

channels = (
    "gesture_strength",
    "torso_strength",
    "weight_shift_strength",
    "asymmetry"
)

profile_checks = 0
pose_samples = 0
range_checks = 0
neutral_checks = 0
repeatability_checks = 0
role_checks = 0
timing_checks = 0
disabled_checks = 0
invalid_checks = 0

results = []

for character_id, profile in profiles.items():

    engine = PersonalityBodyLanguageEngine(
        profile
    )

    print("\nCHARACTER:", character_id)
    print("PERSONALITY:", profile.type)

    for strength in strengths:

        speaker = engine.evaluate(
            "speaker",
            strength
        )

        listener = engine.evaluate(
            "listener",
            strength
        )

        for role in engine.ROLES:

            result = engine.evaluate(
                role,
                strength
            )

            pose_samples += 1

            for channel in channels:

                value = result[channel]

                assert math.isfinite(value)
                assert 0.0 <= value <= 1.0

                range_checks += 1

                if strength <= 0:

                    assert value == 0.0

                    neutral_checks += 1

            assert result == engine.evaluate(
                role,
                strength
            )

            repeatability_checks += 1

            assert (
                0.15
                <= result["transition_duration"]
                <= 0.60
            )

            assert result["motion_speed"] == (
                profile.motion_speed
            )

            timing_checks += 2

        for channel in channels:

            assert (
                listener[channel]
                <= speaker[channel] + 1e-9
            )

            role_checks += 1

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
            PersonalityBodyLanguageEngine(
                disabled_profile
            )
        )

        disabled = disabled_engine.evaluate(
            role,
            1.0
        )

        for channel in channels:

            assert disabled[channel] == 0.0

            disabled_checks += 1

    results.append({

        "character":
            character_id,

        "personality":
            profile.type,

        "speaker":
            engine.evaluate("speaker"),

        "listener":
            engine.evaluate("listener")
    })

    profile_checks += 1

    print("SPEAKER:", engine.evaluate("speaker"))
    print("LISTENER:", engine.evaluate("listener"))
    print("STATUS: PASSED")


for role, strength in (
    ("unknown", 1.0),
    ("speaker", float("nan")),
    ("speaker", float("inf")),
    ("speaker", float("-inf"))
):

    try:

        engine.evaluate(role, strength)

    except ValueError:

        invalid_checks += 1

    else:

        raise AssertionError(
            "Invalid input accepted"
        )


personalities = {
    profile.type
    for profile in profiles.values()
}

assert len(personalities) == 7

assert personalities == set(
    PersonalityBodyLanguageEngine.SETTINGS
)

total = sum((
    profile_checks,
    range_checks,
    neutral_checks,
    repeatability_checks,
    role_checks,
    timing_checks,
    disabled_checks,
    invalid_checks
))

summary = {

    "characters":
        len(profiles),

    "passed":
        profile_checks,

    "failed":
        0,

    "supported_personalities":
        len(personalities),

    "configuration_parameters":
        6,

    "supported_roles":
        2,

    "pose_samples":
        pose_samples,

    "range_checks":
        range_checks,

    "neutral_checks":
        neutral_checks,

    "repeatability_checks":
        repeatability_checks,

    "role_checks":
        role_checks,

    "timing_checks":
        timing_checks,

    "disabled_feature_checks":
        disabled_checks,

    "invalid_input_checks":
        invalid_checks,

    "total_counted_checks":
        total,

    "execution_time":
        round(time.perf_counter() - start, 3)
}

path = (
    OUTPUT
    / "personality_body_language_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY BODY LANGUAGE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE PERSONALITY BODY LANGUAGE SUCCESS")
