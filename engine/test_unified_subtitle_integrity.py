import json

from pathlib import Path
from copy import deepcopy

from unified_presentation_timing_engine import (
    read_json,
    snapshot_episode
)

from unified_subtitle_integrity_validator import (
    validate_unified_subtitle_report
)


ROOT = Path("outputs/subtitle_verification")

EPISODE = Path("outputs/episodes/009_repaired")

sync = read_json(
    ROOT / "episode_009_unified_synchronization.json"
)

report = read_json(
    ROOT / "episode_009_unified_subtitle_report.json"
)

protected = snapshot_episode(EPISODE)

original = deepcopy(report)

original_sync = deepcopy(sync)


def validate(candidate):

    return validate_unified_subtitle_report(
        EPISODE,
        sync,
        candidate,
        language="hi",
        style="karaoke"
    )


result = validate(report)

assert result["valid"] is True

assert result["validated_audio_fingerprints"] == 6

assert result["validated_segments"] == 6

assert result["validated_highlights"] == 5

print("ORIGINAL REPORT: PASSED")


cases = [
    (
        "episode_identity",
        ["episode"],
        "invalid_episode"
    ),
    (
        "timeline_hash",
        ["timeline_sha256"],
        "0" * 64
    ),
    (
        "manifest_hash",
        ["manifest_sha256"],
        "0" * 64
    ),
    (
        "audio_hash",
        ["entries", 1, "audio_sha256"],
        "0" * 64
    ),
    (
        "dialogue_index",
        ["entries", 1, "index"],
        99
    ),
    (
        "speaker",
        ["entries", 1, "speaker"],
        "Invalid"
    ),
    (
        "spoken_text",
        ["entries", 1, "text"],
        "Invalid"
    ),
    (
        "manual_subtitle",
        ["entries", 1, "subtitle_text"],
        "Invalid"
    ),
    (
        "segment_text",
        ["entries", 1, "segments", 0, "formatted_text"],
        "Invalid"
    ),
    (
        "segment_start",
        ["entries", 1, "segments", 0, "start_frame"],
        92
    ),
    (
        "segment_end",
        ["entries", 1, "segments", 0, "end_frame_exclusive"],
        9999
    ),
    (
        "highlight_word",
        [
            "entries", 1, "segments", 0,
            "highlighting", "highlights", 0, "word"
        ],
        "Invalid"
    ),
    (
        "highlight_color",
        [
            "entries", 1, "segments", 0,
            "highlighting", "highlights", 0, "color"
        ],
        "#000000"
    ),
    (
        "segment_count",
        ["summary", "total_segments"],
        999
    ),
    (
        "frame_count",
        ["summary", "frames"],
        999
    ),
    (
        "frame_rate",
        ["summary", "fps"],
        60
    ),
    (
        "resolution",
        ["summary", "resolution"],
        [1920, 1080]
    ),
    (
        "review_flag",
        ["entries", 0, "review_required"],
        False
    ),
    (
        "production_approval",
        ["production_ready"],
        True
    ),
    (
        "render_approval",
        ["render_verified"],
        True
    )
]

passed = 0

for name, path, value in cases:

    candidate = deepcopy(report)

    target = candidate

    for key in path[:-1]:

        target = target[key]

    target[path[-1]] = value

    try:

        validate(candidate)

    except ValueError as error:

        passed += 1

        print(
            "TAMPERING REJECTED:",
            name,
            "|",
            error
        )

    else:

        raise AssertionError(
            f"Tampering accepted: {name}"
        )

assert passed == len(cases)

assert report == original

assert sync == original_sync

assert snapshot_episode(EPISODE) == protected

summary = {
    **result,
    "tampering_tests": len(cases),
    "tampering_rejected": passed,
    "failed": 0
}

destination = ROOT / "unified_subtitle_integrity_report.json"

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("UNIFIED SUBTITLE INTEGRITY SUMMARY")
print("=" * 65)

for key, value in summary.items():

    print(key.upper() + ":", value)

print("REPORT:", destination)

print("UNIFIED SUBTITLE INTEGRITY SUCCESS")
