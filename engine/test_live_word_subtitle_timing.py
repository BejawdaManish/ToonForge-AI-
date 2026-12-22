import json
import time

from pathlib import Path

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)


ROOT = Path(__file__).resolve().parents[1]

EPISODE = (
    ROOT / "outputs" / "episodes" / "009_repaired"
)

SOURCE_REPORT = (
    ROOT
    / "outputs"
    / "subtitle_verification"
    / "episode_009_unified_synchronization.json"
)

OUTPUT = (
    ROOT
    / "outputs"
    / "subtitle_verification"
    / "episode_009_word_timing.json"
)


def main():

    started = time.perf_counter()

    print("=" * 65)
    print("TOONFORGE LIVE WORD SUBTITLE TIMING")
    print("=" * 65)

    source = json.loads(
        SOURCE_REPORT.read_text(encoding="utf-8-sig")
    )

    report = build_episode_word_timing(
        EPISODE,
        source
    )

    assert report["status"] == "PASSED"
    assert report["total_dialogues"] == 6
    assert report["word_level_dialogues"] == 1
    assert report["fallback_dialogues"] == 5
    assert report["total_timed_words"] == 5
    assert report["visible_words"] == 5
    assert report["subframe_words"] == 0
    assert report["fps"] == 30
    assert report["total_frames"] == 489
    assert report["production_integrity"]
    assert not report["production_ready"]

    for entry in report["entries"]:

        assert entry["validation"]["valid"]

        print("-" * 65)

        print("DIALOGUE:", entry["index"])
        print("SOURCE:", entry["source"])
        print("SUBTITLE:", entry["subtitle"])
        print("MODE:", entry["timing_mode"])
        print("START FRAME:", entry["start_frame"])
        print("END FRAME:", entry["end_frame_exclusive"])
        print("REVIEW:", entry["review_required"])

        for word in entry["frame_words"]:

            print(
                "WORD:",
                word["subtitle_word"],
                "| START:",
                word["start_frame"],
                "| END:",
                word["end_frame_exclusive"],
                "| FRAMES:",
                word["frame_count"]
            )

        if not entry["word_level_enabled"]:

            assert not entry["frame_words"]

            print(
                "FALLBACK:",
                entry["fallback_reason"]
            )

    report["execution_time"] = round(
        time.perf_counter() - started,
        3
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("=" * 65)
    print("WORD SUBTITLE TIMING SUMMARY")
    print("=" * 65)

    keys = [
        "total_dialogues",
        "word_level_dialogues",
        "fallback_dialogues",
        "total_timed_words",
        "visible_words",
        "subframe_words",
        "review_required_dialogues",
        "fps",
        "total_frames",
        "protected_files",
        "production_integrity",
        "production_ready",
        "execution_time",
        "status"
    ]

    for key in keys:

        print(f"{key.upper()}: {report[key]}")

    print("REPORT:", OUTPUT)
    print("TOONFORGE WORD SUBTITLE TIMING SUCCESS")


if __name__ == "__main__":
    main()
