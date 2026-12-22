import json

from pathlib import Path

from subtitle_style_preset_engine import (
    available_subtitle_styles,
    get_subtitle_style
)

from subtitle_safe_zone_engine import (
    fit_subtitle_to_safe_zone
)


path = Path(
    "outputs/subtitle_verification/"
    "episode_009_segmentation.json"
)

report = json.loads(
    path.read_text(encoding="utf-8-sig")
)

total = 0
fitted = 0
reduced = 0
failed = 0

for name in available_subtitle_styles():

    print("=" * 65)
    print("STYLE:", name)

    for entry in report["entries"]:

        for segment in entry["segments"]:

            style = get_subtitle_style(
                name,
                language="hi",
                subtitle_text=segment["formatted_text"]
            )

            result = fit_subtitle_to_safe_zone(
                segment,
                style
            )

            total += 1
            fitted += int(result["layout_valid"])
            reduced += int(result["font_reduced"])
            failed += int(not result["layout_valid"])

            print("DIALOGUE:", entry["index"])
            print("TEXT:", segment["formatted_text"])
            print(
                "FONT SIZE:",
                result["original_font_size"],
                "->",
                result["selected_font_size"]
            )
            print(
                "WIDTH:",
                result["measurements"]["measured_width"],
                "/",
                result["safe_zone"]["safe_width"]
            )
            print("SAFE:", result["inside_safe_zone"])
            print("STATUS:", result["status"])
            print("-" * 40)

print("=" * 65)
print("TOTAL_LAYOUTS:", total)
print("FITTED_LAYOUTS:", fitted)
print("FONT_REDUCTIONS:", reduced)
print("FAILED_LAYOUTS:", failed)
print("PRODUCTION_FILES_MODIFIED: False")
print("RENDER_VERIFIED: False")
