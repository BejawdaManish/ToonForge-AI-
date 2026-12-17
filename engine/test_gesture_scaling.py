import json
import math

from pathlib import Path

from gesture_scaling_engine import (
    calculate_gesture_scales,
    adapt_rotation
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/adaptive_gestures"

source = OUTPUT / "proportion_report.json"

characters = json.loads(
    source.read_text(encoding="utf-8-sig")
)

results = []
checks = 0

for character in characters:

    name = character["character"]

    if character["status"] != "passed":
        raise RuntimeError(
            f"Invalid proportion report: {name}"
        )

    scales = calculate_gesture_scales(
        character["proportions"]
    )

    print("\nCHARACTER:", name)

    for side, joints in scales.items():

        for joint, scale in joints.items():

            minimum, maximum = (
                (0.85, 1.15)
                if joint == "wrist"
                else (0.75, 1.25)
            )

            assert math.isfinite(scale)
            assert minimum <= scale <= maximum

            if name == "gamer_01":
                assert abs(scale - 1.0) < 0.0001

            limit = {
                "shoulder": 1.40,
                "elbow": 2.10,
                "wrist": 0.70
            }[joint]

            neutral = adapt_rotation(
                (0, 0, 0), scale, limit
            )

            assert neutral == (0, 0, 0)

            sample = adapt_rotation(
                (0.2, -0.3, 0.1),
                scale,
                limit
            )

            assert abs(sample[0] - 0.2 * scale) < 1e-8
            assert abs(sample[1] + 0.3 * scale) < 1e-8

            extreme = adapt_rotation(
                (10, -10, 10),
                scale,
                limit
            )

            assert extreme == (
                limit, -limit, limit
            )

            checks += 1

            print(
                side.upper(),
                joint.upper(),
                "SCALE:", round(scale, 4)
            )

    results.append({
        "character": name,
        "scales": scales,
        "status": "passed"
    })

    print("SCALING: PASSED")

report = OUTPUT / "scaling_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("TOONFORGE ADAPTIVE SCALING SUMMARY")
print("=" * 60)
print("TOTAL CHARACTERS:", len(results))
print("JOINT TESTS:", checks)
print("PASSED:", len(results))
print("FAILED: 0")
print("REPORT:", report)
print("TOONFORGE ADAPTIVE SCALING SUCCESS")
