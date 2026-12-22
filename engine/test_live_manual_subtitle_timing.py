import json
import hashlib

from copy import deepcopy
from pathlib import Path

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)

from subtitle_priority_engine import (
    resolve_episode_subtitles
)

from manual_subtitle_correspondence_engine import (
    transfer_manual_word_timings
)


EPISODE = Path(
    "outputs/episodes/009_repaired"
)

OUTPUT = Path(
    "outputs/subtitle_verification"
)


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

story = read_json(
    EPISODE / "story.json"
)

timeline = read_json(
    EPISODE / "audio/timeline.json"
)

synchronization = read_json(
    OUTPUT / "episode_009_unified_synchronization.json"
)

word_report = build_episode_word_timing(
    EPISODE,
    synchronization
)

priority = resolve_episode_subtitles(
    story,
    timeline,
    language="hi",
    mode="hinglish"
)

original_word_report = deepcopy(word_report)

entries = []

for index, (word_entry, priority_entry) in enumerate(
    zip(
        word_report["entries"],
        priority["entries"]
    )
):

    assert word_entry["index"] == index
    assert priority_entry["index"] == index

    assert word_entry["speaker"] == (
        priority_entry["speaker"]
    )

    assert word_entry["source"] == (
        priority_entry["spoken_text"]
    )

    verified = (
        word_entry["word_level_enabled"] is True
        and word_entry["frame_timing_valid"] is True
        and word_entry["timing_mode"] == "verified_word_level"
    )

    transferred = transfer_manual_word_timings(
        word_entry["subtitle"],
        priority_entry["subtitle_text"],
        word_entry["timed_words"],
        verified_timing=verified
    )

    if transferred["timing_transferred"]:

        assert verified

        for original, updated in zip(
            word_entry["timed_words"],
            transferred["timed_words"]
        ):

            assert original["start"] == updated["start"]
            assert original["end"] == updated["end"]

            for key in original:

                if key not in {"word", "subtitle_word"}:

                    assert original[key] == updated[key]

    else:

        assert not transferred["timed_words"]
        assert not transferred["word_highlighting_allowed"]

    entry = {
        "index": index,
        "speaker": word_entry["speaker"],
        "audio_sha256": word_entry["audio_sha256"],
        "automatic_subtitle": word_entry["subtitle"],
        "manual_subtitle": priority_entry["subtitle_text"],
        "verified_upstream_timing": verified,
        "transfer": transferred,
        "production_ready": False
    }

    entries.append(entry)

    print("=" * 65)
    print("DIALOGUE:", index)
    print("AUTOMATIC:", entry["automatic_subtitle"])
    print("MANUAL:", entry["manual_subtitle"])
    print("VERIFIED_TIMING:", verified)

    print(
        "CORRESPONDENCE:",
        transferred["word_correspondence_verified"]
    )

    print(
        "TIMING_TRANSFERRED:",
        transferred["timing_transferred"]
    )

    print("REASON:", transferred["reason"])

    for word in transferred["timed_words"]:

        print(
            "WORD:",
            word.get("subtitle_word", word.get("word")),
            word["start"],
            "-->",
            word["end"]
        )


assert original_word_report == word_report

assert before == snapshot()

transferred_count = sum(
    entry["transfer"]["timing_transferred"]
    for entry in entries
)

report = {
    "episode": EPISODE.name,
    "total_dialogues": len(entries),
    "manual_subtitles": priority["manual_overrides"],
    "verified_timing_dialogues": (
        word_report["word_level_dialogues"]
    ),
    "transferred_dialogues": transferred_count,
    "fallback_dialogues": len(entries) - transferred_count,
    "transferred_words": sum(
        len(entry["transfer"]["timed_words"])
        for entry in entries
    ),
    "upstream_report_preserved": True,
    "protected_production_files": len(before),
    "production_files_modified": False,
    "production_ready": False,
    "entries": entries,
    "status": "PASSED"
}

destination = (
    OUTPUT / "episode_009_manual_timing.json"
)

destination.write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("=" * 65)
print("MANUAL SUBTITLE TIMING SUMMARY")
print("=" * 65)

for key, value in report.items():

    if key != "entries":
        print(key.upper() + ":", value)

print("REPORT:", destination)
print("MANUAL SUBTITLE TIMING VALIDATION SUCCESS")
