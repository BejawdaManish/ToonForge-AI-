import math
import json
import time

from pathlib import Path

from orientation_yaw_stabilization_engine import (
    OrientationYawStabilizationEngine
)

from orientation_transition_engine import (
    OrientationTransitionEngine
)


ROOT = Path(__file__).resolve().parents[1]

started = time.perf_counter()

counts = {
    "suites": 0,
    "rear_lock_checks": 0,
    "release_checks": 0,
    "rotation_checks": 0,
    "speed_checks": 0,
    "convergence_checks": 0,
    "reset_checks": 0
}

maximum_speed_ratio = 0.0

for fps in (24, 30, 60):

    for speed in (0.7, 0.85, 0.9, 0.95, 1.0, 1.1, 1.2):

        for side in (-1, 1):

            yaw_engine = OrientationYawStabilizationEngine()

            transition = OrientationTransitionEngine()

            dt = 1.0 / fps

            def update(yaw):

                global maximum_speed_ratio

                state = yaw_engine.evaluate(yaw)

                stable = state["stabilized_yaw"]

                torso = max(
                    -25.0,
                    min(25.0, stable * 0.35)
                )

                head = max(
                    -45.0,
                    min(45.0, stable - torso)
                )

                target = {
                    "head_yaw": head,
                    "head_pitch": 0.0,
                    "torso_yaw": torso,
                    "torso_pitch": 0.0
                }

                result = transition.update(
                    target,
                    dt,
                    motion_speed=speed
                )

                for key in transition.CHANNELS:

                    assert math.isfinite(result[key])

                    assert abs(result[key]) <= (
                        transition.LIMITS[key] + 1e-6
                    )

                    counts["rotation_checks"] += 1

                    limit = (
                        transition.SPEEDS[key] * speed
                    )

                    ratio = (
                        abs(result["velocities"][key])
                        / limit
                    )

                    assert ratio <= 1.000001

                    maximum_speed_ratio = max(
                        maximum_speed_ratio,
                        ratio
                    )

                    counts["speed_checks"] += 1

                return state, result

            # Approach the rear boundary.

            for yaw in range(0, 171):

                update(yaw * side)

            # Repeatedly cross the rear boundary.

            for _ in range(10):

                for yaw in range(170, 191):

                    state, result = update(yaw * side)

                    assert state["rear_lock"]

                    assert state["locked_side"] == side

                    assert (
                        state["stabilized_yaw"] * side > 0
                    )

                    counts["rear_lock_checks"] += 1

                for yaw in range(190, 169, -1):

                    state, result = update(yaw * side)

                    assert state["rear_lock"]

                    assert state["locked_side"] == side

                    counts["rear_lock_checks"] += 1

            # Move beyond the release threshold.

            for yaw in range(190, 221):

                state, result = update(yaw * side)

            assert not state["rear_lock"]

            assert state["stabilized_yaw"] * side < 0

            counts["release_checks"] += 1

            # Verify convergence toward the new side.

            for _ in range(fps * 10):

                state, result = update(220 * side)

            assert abs(
                result["head_yaw"] + 45 * side
            ) <= 0.01

            assert abs(
                result["torso_yaw"] + 25 * side
            ) <= 0.01

            counts["convergence_checks"] += 2

            # Return to neutral.

            for _ in range(fps * 10):

                state, result = update(0)

            for key in transition.CHANNELS:

                assert abs(result[key]) <= 0.01

                counts["convergence_checks"] += 1

            yaw_engine.reset()

            transition.reset()

            assert yaw_engine.locked_side is None

            assert yaw_engine.previous_yaw is None

            assert all(
                value == 0
                for value in transition.states.values()
            )

            counts["reset_checks"] += 3

            counts["suites"] += 1

summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key != "suites"
    ),
    "maximum_speed_ratio": maximum_speed_ratio,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(parents=True, exist_ok=True)

report = output / "yaw_stabilization_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("YAW STABILIZATION VALIDATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE YAW STABILIZATION SUCCESS")