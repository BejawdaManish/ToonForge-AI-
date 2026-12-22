import json

from pathlib import Path

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from subtitle_synchronization_validator import (
    validate_synchronization
)

from subtitle_timing_fallback_engine import (
    resolve_subtitle_timing
)

from subtitle_frame_timing_engine import (
    convert_subtitle_to_frames
)

from subtitle_timing_integrity_validator import (
    validate_subtitle_timing
)


def build_episode_word_timing(
    episode_directory,
    synchronization_report
):

    episode = Path(episode_directory).resolve()
    audio = episode / "audio"

    timeline_path = audio / "timeline.json"
    manifest_path = audio / "audio_manifest.json"

    protected = {
        path: audio_sha256(path)
        for path in episode.rglob("*")
        if path.is_file()
    }

    timeline = json.loads(
        timeline_path.read_text(encoding="utf-8-sig")
    )

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8-sig")
    )

    if synchronization_report["episode"] != episode.name:
        raise ValueError("Episode identity mismatch")

    if synchronization_report["status"] != "PASSED":
        raise ValueError("Invalid synchronization status")

    if synchronization_report["timeline_sha256"] != protected[timeline_path]:
        raise ValueError("Timeline fingerprint mismatch")

    if synchronization_report["manifest_sha256"] != protected[manifest_path]:
        raise ValueError("Manifest fingerprint mismatch")

    if manifest["total_lines"] != len(timeline):
        raise ValueError("Manifest dialogue count mismatch")

    if abs(
        synchronization_report["episode_duration"]
        - manifest["duration"]
    ) > 0.000002:
        raise ValueError("Episode duration mismatch")

    upstream = validate_synchronization(
        synchronization_report,
        timeline,
        audio
    )

    if upstream["valid"] is not True:
        raise ValueError("Upstream synchronization invalid")

    fps = manifest["fps"]
    total_frames = manifest["total_frames"]

    dialogues = synchronization_report["dialogues"]

    if len(dialogues) != len(timeline):
        raise ValueError("Dialogue count mismatch")

    entries = []
    previous_end = 0

    for index, dialogue in enumerate(dialogues):

        if dialogue["index"] != index:
            raise ValueError("Invalid dialogue sequence")

        audio_path = audio / f"line_{index}.wav"

        resolved = resolve_subtitle_timing(
            dialogue
        )

        framed = convert_subtitle_to_frames(
            resolved,
            fps=fps,
            total_frames=total_frames
        )

        validation = validate_subtitle_timing(
            framed,
            dialogue,
            audio_path,
            fps,
            total_frames
        )

        if framed["start_frame"] < previous_end:
            raise ValueError("Overlapping subtitle entries")

        previous_end = framed["end_frame_exclusive"]

        entries.append({
            **framed,
            "validation": validation
        })

    current = {
        path: audio_sha256(path)
        for path in episode.rglob("*")
        if path.is_file()
    }

    if current != protected:
        raise RuntimeError("Protected episode files changed")

    word_level = sum(
        item["word_level_enabled"]
        for item in entries
    )

    return {
        "schema_version": "1.0",
        "episode": episode.name,
        "fps": fps,
        "total_frames": total_frames,
        "duration": manifest["duration"],
        "total_dialogues": len(entries),
        "word_level_dialogues": word_level,
        "fallback_dialogues": len(entries) - word_level,
        "total_timed_words": sum(
            item["frame_word_count"]
            for item in entries
        ),
        "visible_words": sum(
            item["visible_word_count"]
            for item in entries
        ),
        "subframe_words": sum(
            item["subframe_word_count"]
            for item in entries
        ),
        "review_required_dialogues": sum(
            item["review_required"]
            for item in entries
        ),
        "timeline_sha256": protected[timeline_path],
        "manifest_sha256": protected[manifest_path],
        "upstream_validation": upstream,
        "protected_files": len(protected),
        "production_integrity": True,
        "production_ready": False,
        "entries": entries,
        "status": "PASSED",
    }
