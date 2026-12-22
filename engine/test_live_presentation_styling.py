import json

from pathlib import Path
from copy import deepcopy

from unified_presentation_segmentation_engine import (
    build_presentation_styling
)

from unified_presentation_timing_engine import (
    snapshot_episode,
    read_json
)

from subtitle_style_preset_engine import (
    available_subtitle_styles
)


EPISODE = Path("outputs/episodes/009_repaired")

OUTPUT = Path("outputs/subtitle_verification")

sync = read_json(
    OUTPUT / "episode_009_unified_synchronization.json"
)

original_sync = deepcopy(sync)

story = read_json(EPISODE / "story.json")

protected = snapshot_episode(EPISODE)

reports = []

for style in available_subtitle_styles():

    report = build_presentation_styling(
        EPISODE,
        sync,
        language="hi",
        style=style
    )

    timing = report["timing"]
    segmentation = report["segmentation"]
    styling = report["styling"]

    assert report["status"] == "PASSED"

    assert timing["manual_subtitles"] == 6

    assert timing["word_level_dialogues"] == 1

    assert timing["fallback_dialogues"] == 5

    assert segmentation["total_dialogues"] == 6

    assert segmentation["invalid_layouts"] == 0

    assert styling["invalid_layouts"] == 0

    assert report["production_ready"] is False

    assert report["render_verified"] is False

    for index, line in enumerate(story["dialogue"]):

        expected = " ".join(
            line["subtitle_text"].split()
        )

        source = timing["entries"][index]

        segmented = segmentation["entries"][index]

        styled = styling["entries"][index]

        assert source["subtitle"] == expected

        assert segmented["normalized_text"] == expected

        reconstructed = " ".join(
            " ".join(
                segment["formatted_text"].split()
            )
            for segment in styled["segments"]
        )

        assert reconstructed == expected

        if not source["word_level_enabled"]:

            assert segmented["total_segments"] == 1

            for segment in styled["segments"]:

                assert segment["highlighting"]["highlights"] == []

    expected_highlights = (
        5 if style in ("karaoke", "viral") else 0
    )

    assert report["validated_highlights"] == expected_highlights

    destination = OUTPUT / (
        f"episode_009_presentation_{style}.json"
    )

    destination.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    reports.append(report)

    print("=" * 65)
    print("STYLE:", style)
    print("DIALOGUES:", timing["total_dialogues"])
    print("MANUAL_SUBTITLES:", timing["manual_subtitles"])
    print("SEGMENTS:", segmentation["total_segments"])
    print("VERIFIED_SEGMENTS:", segmentation["verified_segments"])
    print("FALLBACK_SEGMENTS:", segmentation["fallback_segments"])
    print("VALIDATED_HIGHLIGHTS:", report["validated_highlights"])
    print("INVALID_LAYOUTS:", styling["invalid_layouts"])
    print("STATUS: PASSED")
    print("REPORT:", destination)

assert sync == original_sync

assert snapshot_episode(EPISODE) == protected

summary = {
    "total_styles": len(reports),
    "passed_styles": len(reports),
    "validated_dialogues": sum(
        item["timing"]["total_dialogues"]
        for item in reports
    ),
    "validated_segments": sum(
        item["validated_segments"]
        for item in reports
    ),
    "validated_highlights": sum(
        item["validated_highlights"]
        for item in reports
    ),
    "protected_production_files": len(protected),
    "production_files_modified": False,
    "upstream_report_preserved": True,
    "render_verified": False,
    "production_ready": False,
    "failed": 0,
    "status": "PASSED"
}

destination = OUTPUT / "presentation_styling_integration.json"

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("PRESENTATION STYLING INTEGRATION SUMMARY")
print("=" * 65)

for key, value in summary.items():

    print(key.upper() + ":", value)

print("REPORT:", destination)

print("PRESENTATION STYLING INTEGRATION SUCCESS")
