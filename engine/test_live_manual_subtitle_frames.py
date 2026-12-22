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

from subtitle_frame_timing_engine import (
    convert_subtitle_to_frames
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

story = read_json(EPISODE / "story.json")

timeline = read_json(
    EPISODE / "audio/timeline.json"
)

sync = read_json(
    OUTPUT / "episode_009_unified_synchronization.json"
)

upstream = build_episode_word_timing(
    EPISODE,
    sync
)

priority = resolve_episode_subtitles(
    story,
    timeline,
    language="hi",
    mode="hinglish"
)

original = deepcopy(upstream)

assert len(upstream["entries"]) == len(priority["entries"])

checks = 0
verified_dialogues = 0
fallback_dialogues = 0

for entry, manual in zip(
    upstream["entries"],
    priority["entries"]
):

    assert entry["index"] == manual["index"]
    assert entry["speaker"] == manual["speaker"]
    assert entry["source"] == manual["spoken_text"]

    transferred = transfer_manual_word_timings(
        entry["subtitle"],
        manual["subtitle_text"],
        entry["timed_words"],
        verified_timing=(
            entry["word_level_enabled"] is True
            and entry["frame_timing_valid"] is True
            and entry["timing_mode"] == "verified_word_level"
        )
    )

    candidate = deepcopy(entry)

    candidate["subtitle"] = manual["subtitle_text"]

    candidate["timed_words"] = transferred["timed_words"]

    candidate["timed_word_count"] = len(
        candidate["timed_words"]
    )

    candidate["word_level_enabled"] = (
        transferred["timing_transferred"]
    )

    if not candidate["word_level_enabled"]:

        candidate["timing_mode"] = "dialogue_level_fallback"

        candidate["review_required"] = True

        candidate["fallback_reason"] = transferred["reason"]

        candidate["start"] = timeline[entry["index"]]["start"]
        candidate["end"] = timeline[entry["index"]]["end"]

        candidate["duration"] = (
            candidate["end"] - candidate["start"]
        )

    framed = convert_subtitle_to_frames(
        candidate,
        fps=upstream["fps"],
        total_frames=upstream["total_frames"]
    )

    assert framed["subtitle"] == manual["subtitle_text"]

    assert framed["audio_sha256"] == entry["audio_sha256"]

    assert framed["production_ready"] is False

    if transferred["timing_transferred"]:

        verified_dialogues += 1

        assert len(framed["frame_words"]) == len(
            entry["frame_words"]
        )

        assert " ".join(
            word["subtitle_word"]
            for word in framed["frame_words"]
        ) == " ".join(manual["subtitle_text"].split())

        for old, new in zip(
            entry["frame_words"],
            framed["frame_words"]
        ):

            for key in old:

                if key not in {"word", "subtitle_word"}:

                    assert old[key] == new[key]

            checks += 1

            print(
                "VERIFIED WORD:",
                new["subtitle_word"],
                new["start_frame"],
                "-->",
                new["end_frame_exclusive"]
            )

    else:

        fallback_dialogues += 1

        assert not framed["frame_words"]

        assert framed["frame_word_count"] == 0

        assert framed["review_required"] is True

    print(
        "DIALOGUE:",
        entry["index"],
        "STATUS: PASSED"
    )

assert upstream == original

assert before == snapshot()

assert verified_dialogues == 1
assert fallback_dialogues == 5
assert checks == 5

print("=" * 65)
print("MANUAL SUBTITLE FRAME VALIDATION SUMMARY")
print("=" * 65)
print("TOTAL_DIALOGUES:", len(priority["entries"]))
print("VERIFIED_DIALOGUES:", verified_dialogues)
print("FALLBACK_DIALOGUES:", fallback_dialogues)
print("VERIFIED_WORD_FRAMES:", checks)
print("UPSTREAM_REPORT_PRESERVED: True")
print("PROTECTED_PRODUCTION_FILES:", len(before))
print("PRODUCTION_FILES_MODIFIED: False")
print("PRODUCTION_READY: False")
print("MANUAL SUBTITLE FRAME VALIDATION SUCCESS")
