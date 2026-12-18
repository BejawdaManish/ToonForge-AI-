import sys
import math
import json
import time

from pathlib import Path
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles
from personality_idle_engine import PersonalityIdleEngine

started = time.perf_counter()

profiles = load_all_profiles()

assert len(profiles) == 11

counts = {
    "characters": len(profiles),
    "suites": 0,
    "frame_checks": 0,
    "determinism_checks": 0,
    "breathing_checks": 0,
    "rotation_checks": 0,
    "independent_phase_checks": 0,
    "neutral_checks": 0,
    "reset_checks": 0
}

for character_id, profile in profiles.items():

    for height, fps, role in product(
        (2.0, 3.0, 4.0),
        (24, 30, 60),
        ("idle", "speaker", "listener")
    ):

        engine = PersonalityIdleEngine(
            profile, height, actor_id="A"
        )

        duplicate = PersonalityIdleEngine(
            profile, height, actor_id="A"
        )

        independent = PersonalityIdleEngine(
            profile, height, actor_id="B"
        )

        assert engine.phase_offset != (
            independent.phase_offset
        )

        counts["independent_phase_checks"] += 1

        dt = 1.0 / fps

        for frame in range(fps * 5):

            result = engine.evaluate(dt, role=role)

            repeated = duplicate.evaluate(
                dt, role=role
            )

            assert result == repeated

            counts["determinism_checks"] += 1

            breathing = result["breathing_offset"]

            assert math.isfinite(breathing)

            assert abs(breathing) <= (
                height * 0.0015 + 1e-8
            )

            counts["breathing_checks"] += 1

            for key, limits in (
                ("torso_rotation", (0.6, 0.4, 0.3)),
                ("left_shoulder_rotation", (0.4, 0.3, 0.2)),
                ("right_shoulder_rotation", (0.4, 0.3, 0.2))
            ):

                for value, limit in zip(
                    result[key], limits
                ):

                    assert math.isfinite(value)

                    assert abs(value) <= (
                        math.radians(limit) + 1e-8
                    )

                    counts["rotation_checks"] += 1

            counts["frame_checks"] += 1

        # Verify smooth release to neutral.

        for _ in range(fps * 12):

            result = engine.evaluate(
                dt,
                role="idle",
                strength=0.0
            )

        channels = (
            (result["breathing_offset"],)
            + result["torso_rotation"]
            + result["left_shoulder_rotation"]
            + result["right_shoulder_rotation"]
        )

        for value in channels:

            assert abs(value) <= 0.0001

            counts["neutral_checks"] += 1

        # Verify deterministic reset.

        engine.reset()

        fresh = PersonalityIdleEngine(
            profile, height, actor_id="A"
        )

        assert engine.evaluate(dt, role=role) == (
            fresh.evaluate(dt, role=role)
        )

        counts["reset_checks"] += 1

        counts["suites"] += 1

    print("PERSONALITY IDLE PASSED:", character_id)

assert counts["suites"] == 297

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

report = output / "personality_idle_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("PERSONALITY IDLE REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PERSONALITY IDLE REGRESSION SUCCESS")