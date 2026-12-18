import math
import json
import time

from pathlib import Path
from itertools import product
from mathutils import Quaternion

from quaternion_composition_engine import (
    QuaternionCompositionEngine
)

started = time.perf_counter()

engine = QuaternionCompositionEngine()

counts = {
    "suites": 0,
    "frame_checks": 0,
    "rotation_limit_checks": 0,
    "continuity_checks": 0,
    "secondary_preservation_checks": 0,
    "clamped_axes": 0
}

maximum_angular_speed = 0.0
maximum_frame_change = 0.0

TOLERANCE = 0.00001

for fps, speed, intensity, baseline in product(
    (24, 30, 60),
    (0.7, 0.85, 0.9, 0.95, 1.0, 1.1, 1.2),
    (0.0, 0.5, 1.0),
    (-20, 0, 20)
):

    previous = None

    limits = tuple(
        map(math.radians, (10, 10, 25))
    )

    total_frames = fps * 12

    for frame in range(total_frames):

        t = frame / fps

        phase = (
            2.0 * math.pi * t * speed / 4.5
        )

        base = tuple(map(math.radians, (
            2.0 * math.sin(phase),
            1.5 * math.cos(phase),
            baseline
        )))

        primary = tuple(map(math.radians, (
            5.0 * math.sin(phase),
            4.0 * math.cos(phase),
            25.0 * math.sin(phase)
        )))

        secondary = tuple(map(math.radians, (
            0.6 * math.sin(phase) * intensity,
            0.4 * math.cos(phase) * intensity,
            0.3 * math.sin(phase) * intensity
        )))

        result = engine.compose(
            base,
            primary,
            secondary,
            limits
        )

        quaternion = Quaternion(
            result["quaternion"]
        ).normalized()

        assert all(
            math.isfinite(v) for v in quaternion
        )

        counts["frame_checks"] += 1

        for axis in range(3):

            actual = result["rotation"][axis]

            lower = min(
                -limits[axis], base[axis]
            )

            upper = max(
                limits[axis], base[axis]
            )

            assert (
                lower - TOLERANCE
                <= actual
                <= upper + TOLERANCE
            )

            counts["rotation_limit_checks"] += 1

            requested = result[
                "requested_secondary_offset"
            ][axis]

            expected = max(
                lower - base[axis],
                min(
                    upper - base[axis],
                    requested
                )
            )

            assert abs(
                result["secondary_offset"][axis]
                - expected
            ) <= TOLERANCE

            counts[
                "secondary_preservation_checks"
            ] += 1

        if previous is not None:

            dot = min(
                1.0,
                abs(previous.dot(quaternion))
            )

            angular_change = math.degrees(
                2.0 * math.acos(dot)
            )

            angular_speed = angular_change * fps

            assert angular_speed <= 90.0, (
                f"Rotation discontinuity: "
                f"{angular_speed}"
            )

            maximum_angular_speed = max(
                maximum_angular_speed,
                angular_speed
            )

            maximum_frame_change = max(
                maximum_frame_change,
                angular_change
            )

            counts["continuity_checks"] += 1

        previous = quaternion.copy()

        counts["clamped_axes"] += (
            result["clamped_axes"]
        )

    counts["suites"] += 1


assert counts["suites"] == 189

summary = {
    **counts,

    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key.endswith("_checks")
    ),

    "maximum_angular_speed":
        maximum_angular_speed,

    "maximum_frame_change":
        maximum_frame_change,

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

ROOT = Path(__file__).resolve().parents[1]

output = ROOT / "outputs/body_language/full_body"

output.mkdir(parents=True, exist_ok=True)

report = output / "rotation_continuity_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("ROTATION CONTINUITY REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print(
    "TOONFORGE ROTATION CONTINUITY SUCCESS"
)