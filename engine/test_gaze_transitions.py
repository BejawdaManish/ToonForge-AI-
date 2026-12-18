
import math
import json

from pathlib import Path

from gaze_transition_engine import (
    GazeTransitionEngine
)

from personality_gaze_engine import (
    PersonalityGazeEngine
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/gaze"

FPS_VALUES = (24, 30, 60)

TARGETS = [
    (0, 0),
    (12, 0),
    (-12, 0),
    (0, 8),
    (0, -8),
    (8, 5),
    (-8, -5),
    (0, 0)
]


def test_profile(name, fps):

    personality = PersonalityGazeEngine(name)

    speed = personality.profile["speed"]

    engine = GazeTransitionEngine()

    dt = 1.0 / fps

    checks = 0
    speed_checks = 0
    envelope_checks = 0
    convergence_checks = 0
    maximum_velocity = 0.0

    for yaw, pitch in TARGETS:

        for frame in range(fps * 3):

            for side in engine.SIDES:

                previous = dict(
                    engine.states[side]
                )

                state = engine.update_eye(
                    side,
                    yaw,
                    pitch,
                    dt,
                    speed
                )

                velocity = math.hypot(
                    state["yaw"] - previous["yaw"],
                    state["pitch"] - previous["pitch"]
                ) / dt

                maximum_velocity = max(
                    maximum_velocity,
                    velocity
                )

                assert velocity <= (
                    engine.maximum_speed * speed
                    + 0.000001
                )

                speed_checks += 1

                envelope = (
                    state["yaw"] / 12.0
                ) ** 2 + (
                    state["pitch"] / 8.0
                ) ** 2

                assert envelope <= 1.000001

                envelope_checks += 1

                assert all(
                    math.isfinite(v)
                    for v in state.values()
                )

                checks += 1

        for side in engine.SIDES:

            state = engine.states[side]

            assert abs(
                state["yaw"] - yaw
            ) < 0.001

            assert abs(
                state["pitch"] - pitch
            ) < 0.001

            convergence_checks += 1

    # Verify independent eye state.

    engine.reset()

    engine.update_eye(
        "Left", 10, 0, dt, speed
    )

    assert engine.states["Left"]["yaw"] > 0

    assert engine.states["Right"]["yaw"] == 0

    engine.update_eye(
        "Right", -10, 0, dt, speed
    )

    assert engine.states["Right"]["yaw"] < 0

    engine.reset()

    for state in engine.states.values():

        assert state["yaw"] == 0
        assert state["pitch"] == 0

    print(
        name.upper(),
        "FPS:", fps,
        "CHECKS:", checks,
        "PASSED"
    )

    return {
        "personality": name,
        "fps": fps,
        "frame_checks": checks,
        "speed_checks": speed_checks,
        "envelope_checks": envelope_checks,
        "convergence_checks": convergence_checks,
        "maximum_velocity": maximum_velocity
    }


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    results = []
    failures = []

    for name in PersonalityGazeEngine.PROFILES:

        for fps in FPS_VALUES:

            try:

                results.append(
                    test_profile(name, fps)
                )

            except Exception as error:

                failures.append({
                    "personality": name,
                    "fps": fps,
                    "error": repr(error)
                })

                print(
                    "FAILED:", name, fps, repr(error)
                )

    summary = {
        "personalities": len(
            PersonalityGazeEngine.PROFILES
        ),
        "fps_configurations": len(FPS_VALUES),
        "total_suites": len(results) + len(failures),
        "passed": len(results),
        "failed": len(failures)
    }

    for key in (
        "frame_checks",
        "speed_checks",
        "envelope_checks",
        "convergence_checks"
    ):

        summary[key] = sum(
            result[key] for result in results
        )

    summary["results"] = results
    summary["failures"] = failures

    report = OUTPUT / "gaze_transition_report.json"

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("NATURAL GAZE TRANSITION SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key not in ("results", "failures"):

            print(key.upper(), ":", value)

    print("REPORT:", report)

    if failures:

        raise RuntimeError(
            "Gaze transition validation failed"
        )

    print("TOONFORGE GAZE TRANSITION SUCCESS")


if __name__ == "__main__":

    main()
