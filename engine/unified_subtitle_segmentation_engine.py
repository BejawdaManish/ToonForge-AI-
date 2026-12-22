from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)

from subtitle_segment_timing_engine import (
    synchronize_subtitle_segments
)

from subtitle_segmentation_integrity_validator import (
    validate_subtitle_segmentation
)


def snapshot_episode(directory):

    return {
        str(path.relative_to(directory)): audio_sha256(path)
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def build_episode_segmentation(
    episode_directory,
    synchronization_report,
    max_chars_per_line=34,
    target_cps=17,
    maximum_cps=20
):

    episode = Path(episode_directory).resolve()

    if not episode.is_dir():
        raise ValueError("Episode directory not found")

    protected = snapshot_episode(episode)

    original_report = deepcopy(synchronization_report)

    word_report = build_episode_word_timing(
        episode,
        synchronization_report
    )

    if word_report["status"] != "PASSED":
        raise ValueError("Word timing validation failed")

    if not word_report["production_integrity"]:
        raise ValueError("Upstream production integrity failed")

    fps = word_report["fps"]

    total_frames = word_report["total_frames"]

    entries = []

    previous_frame = 0

    for index, entry in enumerate(word_report["entries"]):

        if entry["index"] != index:
            raise ValueError("Invalid dialogue sequence")

        audio_path = (
            episode / "audio" / f"line_{index}.wav"
        )

        report = synchronize_subtitle_segments(
            entry,
            fps=fps,
            total_frames=total_frames,
            max_chars_per_line=max_chars_per_line,
            target_cps=target_cps,
            maximum_cps=maximum_cps
        )

        validation = validate_subtitle_segmentation(
            report,
            entry,
            audio_path,
            fps=fps,
            total_frames=total_frames,
            max_chars_per_line=max_chars_per_line,
            target_cps=target_cps,
            maximum_cps=maximum_cps
        )

        if not validation["valid"]:
            raise ValueError("Segmentation validation failed")

        for segment in report["segments"]:

            if segment["start_frame"] < previous_frame:
                raise ValueError("Overlapping episode subtitles")

            previous_frame = segment["end_frame_exclusive"]

        entries.append({
            **report,
            "validation": validation
        })

    if len(entries) != word_report["total_dialogues"]:
        raise ValueError("Incomplete episode coverage")

    if synchronization_report != original_report:
        raise RuntimeError("Synchronization report modified")

    if snapshot_episode(episode) != protected:
        raise RuntimeError("Production files modified")

    return {
        "schema_version": "1.0",
        "episode": episode.name,
        "fps": fps,
        "total_frames": total_frames,
        "duration": word_report["duration"],
        "total_dialogues": len(entries),
        "total_segments": sum(
            entry["total_segments"]
            for entry in entries
        ),
        "verified_segments": sum(
            entry["verified_segments"]
            for entry in entries
        ),
        "fallback_segments": sum(
            entry["fallback_segments"]
            for entry in entries
        ),
        "visible_segments": sum(
            entry["visible_segments"]
            for entry in entries
        ),
        "invalid_layouts": sum(
            entry["invalid_layouts"]
            for entry in entries
        ),
        "review_required_dialogues": sum(
            entry["review_required"]
            for entry in entries
        ),
        "review_required_segments": sum(
            entry["review_required_segments"]
            for entry in entries
        ),
        "validated_words": sum(
            entry["validation"]["validated_words"]
            for entry in entries
        ),
        "max_chars_per_line": max_chars_per_line,
        "target_cps": target_cps,
        "maximum_cps": maximum_cps,
        "timeline_sha256": word_report["timeline_sha256"],
        "manifest_sha256": word_report["manifest_sha256"],
        "protected_files": len(protected),
        "production_integrity": True,
        "text_integrity": True,
        "audio_integrity": True,
        "timing_integrity": True,
        "frame_integrity": True,
        "production_ready": False,
        "entries": entries,
        "status": "PASSED"
    }
