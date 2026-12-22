import json

from pathlib import Path

from unified_subtitle_styling_engine import (
    build_episode_subtitle_styling
)

from subtitle_styling_integrity_validator import (
    validate_subtitle_styling
)

from subtitle_style_preset_engine import (
    available_subtitle_styles
)


root = Path("outputs/subtitle_verification")

destination = root / "styling_previews"

destination.mkdir(parents=True, exist_ok=True)


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


words = read_json(
    root / "episode_009_word_timing.json"
)

segments = read_json(
    root / "episode_009_segmentation.json"
)

timeline = read_json(
    Path(
        "outputs/episodes/009_repaired/audio/timeline.json"
    )
)

for name in available_subtitle_styles():

    report = build_episode_subtitle_styling(
        words,
        segments,
        timeline,
        style_name=name
    )

    validation = validate_subtitle_styling(
        report,
        words,
        segments,
        timeline,
        style_name=name
    )

    path = destination / f"{name}_styling.json"

    path.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("STYLE:", name)
    print("DIALOGUES:", report["total_dialogues"])
    print("SEGMENTS:", report["total_segments"])
    print("HIGHLIGHTED_WORDS:", report["highlighted_words"])
    print("ANIMATED_SEGMENTS:", report["animated_segments"])
    print("FITTED_SEGMENTS:", report["fitted_segments"])
    print("FONT_REDUCTIONS:", report["font_reductions"])
    print("VALIDATED_KEYFRAMES:", validation["validated_keyframes"])
    print("STATUS:", validation["status"])
    print("REPORT:", path)

print("=" * 60)
print("ALL STYLING REPORTS GENERATED")
