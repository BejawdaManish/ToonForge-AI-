from pathlib import Path
from copy import deepcopy

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode,
    read_json
)

from subtitle_audio_provenance_engine import (
    validate_bound_audio,
    audio_sha256
)


def validate_unified_subtitle_report(
    episode_directory,
    synchronization_report,
    report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    episode = Path(episode_directory).resolve()

    protected = snapshot_episode(episode)

    original_report = deepcopy(report)

    original_sync = deepcopy(synchronization_report)

    if report["status"] != "PASSED":
        raise ValueError("Invalid report status")

    if report["production_ready"] is not False:
        raise ValueError("Unexpected production approval")

    if report["render_verified"] is not False:
        raise ValueError("Unexpected rendering approval")

    if report["episode"] != episode.name:
        raise ValueError("Episode identity mismatch")

    if report["language"] != language:
        raise ValueError("Language mismatch")

    if report["style_name"] != style:
        raise ValueError("Subtitle style mismatch")

    timeline_path = episode / "audio/timeline.json"

    manifest_path = episode / "audio/audio_manifest.json"

    if report["timeline_sha256"] != audio_sha256(timeline_path):
        raise ValueError("Timeline fingerprint mismatch")

    if report["manifest_sha256"] != audio_sha256(manifest_path):
        raise ValueError("Manifest fingerprint mismatch")

    story = read_json(episode / "story.json")

    timeline = read_json(timeline_path)

    manifest = read_json(manifest_path)

    entries = report["entries"]

    summary = report["summary"]

    if not (
        len(entries)
        == len(story["dialogue"])
        == len(timeline)
        == manifest["total_lines"]
        == summary["subtitles"]
    ):
        raise ValueError("Dialogue count mismatch")

    if summary["frames"] != manifest["total_frames"]:
        raise ValueError("Frame count mismatch")

    if summary["fps"] != manifest["fps"]:
        raise ValueError("Frame rate mismatch")

    if summary["resolution"] != [width, height]:
        raise ValueError("Resolution mismatch")

    audio_checks = 0

    segment_checks = 0

    highlight_checks = 0

    previous_frame = 0

    for index, entry in enumerate(entries):

        line = timeline[index]

        if entry["index"] != index + 1:
            raise ValueError("Invalid production index")

        if entry["dialogue_index"] != index:
            raise ValueError("Invalid internal index")

        if entry["speaker"] != line["speaker"]:
            raise ValueError("Speaker mismatch")

        if entry["text"] != line["text"]:
            raise ValueError("Spoken text mismatch")

        if entry["production_ready"] is not False:
            raise ValueError("Unexpected dialogue approval")

        validate_bound_audio(
            entry,
            episode / "audio" / f"line_{index}.wav"
        )

        audio_checks += 1

        if entry["segment_count"] != len(entry["segments"]):
            raise ValueError("Segment count mismatch")

        for segment in entry["segments"]:

            start = segment["start_frame"]

            end = segment["end_frame_exclusive"]

            if type(start) is not int or type(end) is not int:
                raise ValueError("Invalid frame type")

            if not (
                0 <= previous_frame
                <= start <= end
                <= summary["frames"]
            ):
                raise ValueError("Invalid segment frame interval")

            if segment["production_ready"] is not False:
                raise ValueError("Unexpected segment approval")

            previous_frame = end

            segment_checks += 1

            highlights = segment["highlighting"]["highlights"]

            if not entry["word_level_enabled"] and highlights:
                raise ValueError("Unverified word highlighting")

            highlight_checks += len(highlights)

    if segment_checks != summary["total_segments"]:
        raise ValueError("Incorrect segment summary")

    if highlight_checks != summary["highlighted_words"]:
        raise ValueError("Incorrect highlight summary")

    expected = build_unified_subtitle_report(
        episode,
        synchronization_report,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    if report != expected:

        changed = sorted(
            key for key in set(report) | set(expected)
            if report.get(key) != expected.get(key)
        )

        raise ValueError(
            "Unified report reconstruction mismatch: "
            + ", ".join(changed)
        )

    if report != original_report:
        raise RuntimeError("Input report modified")

    if synchronization_report != original_sync:
        raise RuntimeError("Synchronization report modified")

    if snapshot_episode(episode) != protected:
        raise RuntimeError("Production files modified")

    return {
        "valid": True,
        "episode": episode.name,
        "validated_dialogues": len(entries),
        "validated_audio_fingerprints": audio_checks,
        "validated_segments": segment_checks,
        "validated_highlights": highlight_checks,
        "timeline_integrity": True,
        "manifest_integrity": True,
        "report_reconstruction_valid": True,
        "input_report_preserved": True,
        "protected_files": len(protected),
        "production_files_modified": False,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }
