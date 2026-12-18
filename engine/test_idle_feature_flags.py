import sys
import json
import time

from pathlib import Path
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles
from personality_idle_engine import PersonalityIdleEngine

started = time.perf_counter()


class FeatureOverride:

    def __init__(self, profile, disabled):

        self.profile = profile
        self.disabled = set(disabled)

    def __getattr__(self, name):

        return getattr(self.profile, name)

    def enabled(self, feature):

        if feature in self.disabled:
            return False

        return self.profile.enabled(feature)


def channels(result):

    return (
        (result["breathing_offset"],)
        + result["torso_rotation"]
        + result["left_shoulder_rotation"]
        + result["right_shoulder_rotation"]
    )


profiles = load_all_profiles()

assert len(profiles) == 11

counts = {
    "characters": len(profiles),
    "suites": 0,
    "disabled_gesture_checks": 0,
    "disabled_listener_checks": 0,
    "neutral_release_checks": 0,
    "unaffected_role_checks": 0
}

for character_id, profile in profiles.items():

    for fps, role in product(
        (24, 30, 60),
        ("idle", "speaker", "listener")
    ):

        dt = 1.0 / fps

        # Test disabled gestures.

        override = FeatureOverride(
            profile, {"gestures"}
        )

        engine = PersonalityIdleEngine(
            override, 3.0, actor_id="A"
        )

        for _ in range(fps * 5):

            result = engine.evaluate(
                dt, role=role
            )

            for value in channels(result):

                assert abs(value) <= 1e-8

                counts["disabled_gesture_checks"] += 1

        # Test disabled listener reactions.

        override = FeatureOverride(
            profile, {"listener_reactions"}
        )

        engine = PersonalityIdleEngine(
            override, 3.0, actor_id="A"
        )

        reference = PersonalityIdleEngine(
            profile, 3.0, actor_id="A"
        )

        for _ in range(fps * 5):

            result = engine.evaluate(
                dt, role=role
            )

            original = reference.evaluate(
                dt, role=role
            )

            if role == "listener":

                for value in channels(result):

                    assert abs(value) <= 1e-8

                    counts["disabled_listener_checks"] += 1

            else:

                assert channels(result) == channels(original)

                counts["unaffected_role_checks"] += 1

        # Disable gestures during active animation.

        override = FeatureOverride(profile, set())

        engine = PersonalityIdleEngine(
            override, 3.0, actor_id="A"
        )

        for _ in range(fps * 5):

            engine.evaluate(dt, role=role)

        override.disabled.add("gestures")

        for _ in range(fps * 12):

            result = engine.evaluate(
                dt, role=role
            )

        for value in channels(result):

            assert abs(value) <= 0.0001

            counts["neutral_release_checks"] += 1

        counts["suites"] += 1

    print("FEATURE FLAGS PASSED:", character_id)


assert counts["suites"] == 99

summary = {
    **counts,

    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key not in ("characters", "suites")
    ),

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

report = output / "idle_feature_flags_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("IDLE FEATURE FLAGS REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE IDLE FEATURE FLAGS SUCCESS")