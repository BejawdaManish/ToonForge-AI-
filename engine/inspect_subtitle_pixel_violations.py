import json

from pathlib import Path
from collections import Counter

path = Path(
    "outputs/subtitle_verification/"
    "styling_previews/pixel_validation_report.json"
)

report = json.loads(
    path.read_text(encoding="utf-8-sig")
)

for style in report["reports"]:

    counts = Counter()

    maximum = {
        "left": 0,
        "right": 0,
        "top": 0,
        "bottom": 0
    }

    for failure in style["failures"]:

        if failure["reason"] != "Safe-zone violation":
            continue

        bounds = failure["bounds"]

        overflow = {
            "left": max(0, 60 - bounds["left"]),
            "right": max(0, bounds["right"] - 599),
            "top": max(0, 140 - bounds["top"]),
            "bottom": max(0, bounds["bottom"] - 1019)
        }

        for direction, pixels in overflow.items():

            if pixels > 0:

                counts[direction] += 1

                maximum[direction] = max(
                    maximum[direction],
                    pixels
                )

    print("=" * 60)
    print("STYLE:", style["style"])
    print("TOTAL_VIOLATIONS:", style["safe_zone_violations"])

    for direction in maximum:

        print(
            direction.upper(),
            "VIOLATIONS:", counts[direction],
            "MAX_OVERFLOW:", maximum[direction],
            "pixels"
        )

print("=" * 60)
print("SAFE-ZONE DIAGNOSTICS COMPLETED")
