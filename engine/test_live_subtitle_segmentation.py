import json
import time

from pathlib import Path

from unified_subtitle_segmentation_engine import (
    build_episode_segmentation,
    snapshot_episode
)


ROOT = Path(__file__).resolve().parents[1]

EPISODE = ROOT / "outputs" / "episodes" / "009_repaired"

SYNC_REPORT = (
    ROOT / "outputs" / "subtitle_verification"
    / "episode_009_unified_synchronization.json"
)

OUTPUT = (
    ROOT / "outputs" / "subtitle_verification"
    / "episode_009_segmentation.json"
)


def main():

    started = time.perf_counter()

    print("=" * 65)
    print("TOONFORGE LIVE SUBTITLE SEGMENTATION")
    print("=" * 65)

    protected = snapshot_episode(EPISODE)

    synchronization = json.loads(
        SYNC_REPORT.read_text(encoding="utf-8-sig")
    )

    report = build_episode_segmentation(
        EPISODE,
        synchronization
    )

    assert report["status"] == "PASSED"
    assert report["total_dialogues"] == 6
    assert report["fps"] == 30
    assert report["total_frames"] == 489
    assert report["fallback_segments"] == 5
    assert report["verified_segments"] >= 1
    assert report["production_integrity"]
    assert report["audio_integrity"]
    assert report["text_integrity"]
    assert report["timing_integrity"]
    assert report["frame_integrity"]
    assert not report["production_ready"]

    for entry in report["entries"]:

        assert entry["validation"]["valid"]

        reconstructed = " ".join(
            segment["text"]
            for segment in entry["segments"]
        )

        assert reconstructed == entry["normalized_text"]

        print()
        print("-" * 65)
        print("DIALOGUE:", entry["index"])
        print("SPEAKER:", entry["speaker"])
        print("MODE:", entry["timing_mode"])
        print("SEGMENTS:", entry["total_segments"])
        print("REVIEW REQUIRED:", entry["review_required"])

        for segment in entry["segments"]:

            print()
            print("SUBTITLE:")
            print(segment["formatted_text"])

            print(
                "TIME:",
                round(segment["start"], 4),
                "->",
                round(segment["end"], 4)
            )

            print(
                "FRAMES:",
                segment["start_frame"],
                "->",
                segment["end_frame_exclusive"]
            )

            print(
                "CPS:",
                segment["characters_per_second"]
            )

            print("LAYOUT VALID:", segment["layout_valid"])

            print(
                "READING SPEED:",
                segment["reading_speed"]
            )

            print(
                "TIMING SOURCE:",
                segment["timing_source"]
            )

    assert snapshot_episode(EPISODE) == protected

    report["execution_time"] = round(
        time.perf_counter() - started, 4
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print()
    print("=" * 65)
    print("LIVE SUBTITLE SEGMENTATION SUMMARY")
    print("=" * 65)

    for key in [
        "total_dialogues",
        "total_segments",
        "verified_segments",
        "fallback_segments",
        "visible_segments",
        "invalid_layouts",
        "validated_words",
        "review_required_dialogues",
        "review_required_segments",
        "fps",
        "total_frames",
        "protected_files",
        "production_integrity",
        "audio_integrity",
        "text_integrity",
        "timing_integrity",
        "frame_integrity",
        "production_ready",
        "execution_time"
    ]:

        print(f"{key.upper()}: {report[key]}")

    print("REPORT:", OUTPUT)
    print("FAILED: 0")
    print("TOONFORGE LIVE SUBTITLE SEGMENTATION SUCCESS")


if __name__ == "__main__":
    main()
