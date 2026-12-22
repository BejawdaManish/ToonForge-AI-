import json
import hashlib

from pathlib import Path
from copy import deepcopy

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)

from unified_subtitle_segmentation_engine import (
    build_episode_segmentation
)

from unified_subtitle_styling_engine import (
    build_episode_subtitle_styling
)

from subtitle_highlight_contrast_engine import (
    evaluate_highlight_contrast
)

from subtitle_style_preset_engine import (
    available_subtitle_styles,
    rgb_to_ass
)


EPISODE = Path("outputs/episodes/009_repaired")

OUTPUT = Path("outputs/subtitle_verification")


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def snapshot():

    return {
        str(path.relative_to(EPISODE)):
        hashlib.sha256(path.read_bytes()).hexdigest()

        for path in EPISODE.rglob("*")
        if path.is_file()
    }


before = snapshot()

timeline = read_json(
    EPISODE / "audio/timeline.json"
)

sync = read_json(
    OUTPUT / "episode_009_unified_synchronization.json"
)

words = build_episode_word_timing(
    EPISODE,
    sync
)

segments = build_episode_segmentation(
    EPISODE,
    sync
)

original_words = deepcopy(words)
original_segments = deepcopy(segments)
original_timeline = deepcopy(timeline)

emotions = (
    "neutral",
    "happy",
    "sad",
    "angry",
    "surprised",
    "confused"
)

reports = []

total_highlights = 0
total_adjustments = 0
total_segments = 0

for name in available_subtitle_styles():

    for emotion in emotions:

        modified_timeline = deepcopy(timeline)

        for line in modified_timeline:
            line["emotion"] = emotion

        for punchline in (False, True):

            report = build_episode_subtitle_styling(
                words,
                segments,
                modified_timeline,
                style_name=name,
                explicit_punchlines=(
                    [1] if punchline else []
                )
            )

            assert report["status"] == "PASSED"
            assert report["production_ready"] is False

            highlights = 0
            adjustments = 0

            for entry in report["entries"]:

                for segment in entry["segments"]:

                    total_segments += 1

                    style = segment["style"]

                    contrast = segment[
                        "highlight_contrast"
                    ]

                    assert contrast[
                        "primary_color_preserved"
                    ] is True

                    assert style["primary_color"] == (
                        contrast["style"]["primary_color"]
                    )

                    assert style["active_color"] == (
                        contrast["resolved_active_color"]
                    )

                    assert style["active_ass_color"] == (
                        rgb_to_ass(style["active_color"])
                    )

                    if contrast["color_adjusted"]:
                        adjustments += 1

                    active = segment[
                        "highlighting"
                    ]["highlights"]

                    for highlight in active:

                        assert words["entries"][
                            entry["index"]
                        ]["word_level_enabled"] is True

                        assert highlight["color"] == (
                            style["active_color"]
                        )

                        assert highlight["ass_color"] == (
                            rgb_to_ass(highlight["color"])
                        )

                        measured = evaluate_highlight_contrast(
                            style["primary_color"],
                            highlight["color"],
                            style["outline_color"]
                        )

                        assert measured["contrast_valid"]

                        highlights += 1

                    if not style["word_highlighting"]:
                        assert not active

                    if contrast["fallback_required"]:
                        assert not active
                        assert segment["review_required"]

            total_highlights += highlights
            total_adjustments += adjustments

            reports.append({
                "style": name,
                "emotion": emotion,
                "punchline": punchline,
                "highlights": highlights,
                "color_adjustments": adjustments,
                "status": "PASSED"
            })

            print(
                "STYLE:", name,
                "EMOTION:", emotion,
                "PUNCHLINE:", punchline,
                "HIGHLIGHTS:", highlights,
                "ADJUSTMENTS:", adjustments,
                "PASSED"
            )

assert words == original_words
assert segments == original_segments
assert timeline == original_timeline

assert before == snapshot()

assert len(reports) == 60
assert total_highlights > 0
assert total_adjustments > 0

summary = {
    "total_configurations": len(reports),
    "passed_configurations": len(reports),
    "validated_segments": total_segments,
    "validated_highlights": total_highlights,
    "adaptive_color_adjustments": total_adjustments,
    "protected_production_files": len(before),
    "production_files_modified": False,
    "upstream_reports_preserved": True,
    "production_ready": False,
    "failed": 0,
    "reports": reports
}

destination = OUTPUT / "highlight_contrast_integration.json"

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("HIGHLIGHT CONTRAST INTEGRATION SUMMARY")
print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", destination)
print("HIGHLIGHT CONTRAST INTEGRATION SUCCESS")
