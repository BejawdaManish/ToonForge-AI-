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

from subtitle_highlight_identity_validator import (
    validate_highlight_identity
)

from subtitle_style_preset_engine import (
    available_subtitle_styles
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

validated_segments = 0
validated_words = 0
tampering_checks = 0

reference = None

for name in available_subtitle_styles():

    report = build_episode_subtitle_styling(
        words,
        segments,
        timeline,
        style_name=name
    )

    assert report["status"] == "PASSED"

    count = 0

    for entry in report["entries"]:

        source = words["entries"][entry["index"]]

        for segment in entry["segments"]:

            result = validate_highlight_identity(
                source,
                segment
            )

            assert result["status"] == "PASSED"

            validated_segments += 1

            validated_words += result["validated_words"]

            count += result["validated_words"]

            if result["validated_words"] and reference is None:

                reference = (
                    deepcopy(source),
                    deepcopy(segment)
                )

    print(
        "STYLE:", name,
        "VERIFIED_WORDS:", count,
        "PASSED"
    )


assert reference is not None

source, segment = reference


def reject(name, modify):

    global tampering_checks

    candidate = deepcopy(segment)
    candidate_source = deepcopy(source)

    modify(candidate_source, candidate)

    try:

        validate_highlight_identity(
            candidate_source,
            candidate
        )

    except ValueError as error:

        tampering_checks += 1

        print(
            "TAMPERING:", name,
            "REJECTED:", str(error)
        )

    else:

        raise AssertionError(
            "Tampering accepted: " + name
        )


def first_highlight(segment):

    return segment["highlighting"]["highlights"][0]


reject(
    "Incorrect word",
    lambda w, s: first_highlight(s).update(
        word="incorrect"
    )
)

reject(
    "Incorrect global index",
    lambda w, s: first_highlight(s).update(
        word_index=99
    )
)

reject(
    "Incorrect local index",
    lambda w, s: first_highlight(s).update(
        segment_word_index=99
    )
)

reject(
    "Modified start frame",
    lambda w, s: first_highlight(s).update(
        start_frame=first_highlight(s)["start_frame"] + 1
    )
)

reject(
    "Modified end frame",
    lambda w, s: first_highlight(s).update(
        end_frame_exclusive=(
            first_highlight(s)["end_frame_exclusive"] + 1
        )
    )
)

reject(
    "Incorrect frame count",
    lambda w, s: first_highlight(s).update(
        frame_count=999
    )
)

reject(
    "Incorrect highlight color",
    lambda w, s: first_highlight(s).update(
        color="#000000"
    )
)

reject(
    "Incorrect ASS color",
    lambda w, s: first_highlight(s).update(
        ass_color="&H00000000"
    )
)

reject(
    "Fabricated timing source",
    lambda w, s: first_highlight(s).update(
        timing_source="estimated"
    )
)

reject(
    "Missing highlight",
    lambda w, s: s["highlighting"]["highlights"].pop()
)

reject(
    "Duplicate highlight",
    lambda w, s: s["highlighting"]["highlights"].append(
        deepcopy(first_highlight(s))
    )
)

reject(
    "Reordered highlights",
    lambda w, s: s["highlighting"]["highlights"].reverse()
)

reject(
    "Incorrect highlight count",
    lambda w, s: s["highlighting"].update(
        highlight_count=999
    )
)

reject(
    "Unverified timing",
    lambda w, s: w.update(
        word_level_enabled=False
    )
)

reject(
    "Disabled highlighting",
    lambda w, s: s["style"].update(
        word_highlighting=False
    )
)

reject(
    "Modified subtitle",
    lambda w, s: s.update(
        formatted_text="incorrect subtitle"
    )
)

reject(
    "Modified animation highlights",
    lambda w, s: s["animation"].update(
        highlights=[]
    )
)

reject(
    "Invalid segment boundary",
    lambda w, s: s.update(
        end_frame_exclusive=-1
    )
)

assert words == original_words
assert segments == original_segments
assert timeline == original_timeline
assert before == snapshot()

assert validated_segments == 30
assert validated_words == 10
assert tampering_checks == 18

summary = {
    "validated_styles": 5,
    "validated_segments": validated_segments,
    "validated_highlight_words": validated_words,
    "tampering_checks": tampering_checks,
    "tampering_rejected": tampering_checks,
    "protected_production_files": len(before),
    "production_files_modified": False,
    "upstream_reports_preserved": True,
    "production_ready": False,
    "failed": 0,
    "status": "PASSED"
}

destination = (
    OUTPUT / "highlight_identity_validation.json"
)

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("HIGHLIGHT IDENTITY VALIDATION SUMMARY")
print("=" * 65)

for key, value in summary.items():

    print(key.upper() + ":", value)

print("REPORT:", destination)
print("HIGHLIGHT IDENTITY VALIDATION SUCCESS")
