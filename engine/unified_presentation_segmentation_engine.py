from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from unified_presentation_timing_engine import (
    build_presentation_timing,
    snapshot_episode,
    read_json
)

from subtitle_segment_timing_engine import (
    synchronize_subtitle_segments
)

from subtitle_segmentation_integrity_validator import (
    validate_subtitle_segmentation
)

from unified_subtitle_styling_engine import (
    build_episode_subtitle_styling
)

from subtitle_highlight_identity_validator import (
    validate_highlight_identity
)


def build_presentation_segmentation(
    episode_directory,
    synchronization_report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280,
    max_chars_per_line=34,
    target_cps=17,
    maximum_cps=20
):

    episode = Path(episode_directory).resolve()

    protected = snapshot_episode(episode)

    original_sync = deepcopy(synchronization_report)

    timing = build_presentation_timing(
        episode,
        synchronization_report,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    original_timing = deepcopy(timing)

    fps = timing["fps"]
    total_frames = timing["total_frames"]

    entries = []
    previous_frame = 0

    for index, entry in enumerate(timing["entries"]):

        if entry["index"] != index:
            raise ValueError("Invalid dialogue sequence")

        if entry["presentation_validation"]["valid"] is not True:
            raise ValueError("Invalid presentation timing")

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

        if validation["valid"] is not True:
            raise ValueError("Segmentation validation failed")

        expected = " ".join(entry["subtitle"].split())

        if report["normalized_text"] != expected:
            raise ValueError("Presentation text modified")

        for segment in report["segments"]:

            if segment["start_frame"] < previous_frame:
                raise ValueError("Overlapping subtitle segments")

            previous_frame = segment["end_frame_exclusive"]

        if not entry["word_level_enabled"]:

            if report["total_segments"] != 1:
                raise ValueError("Unsafe fallback segmentation")

            if report["verified_segments"] != 0:
                raise ValueError("Fabricated segment timing")

        entries.append({
            **report,
            "validation": validation
        })

    if len(entries) != timing["total_dialogues"]:
        raise ValueError("Incomplete dialogue coverage")

    if timing != original_timing:
        raise RuntimeError("Presentation timing modified")

    if synchronization_report != original_sync:
        raise RuntimeError("Synchronization report modified")

    if snapshot_episode(episode) != protected:
        raise RuntimeError("Production files modified")

    segmentation = {
        "schema_version": "1.0",
        "episode": episode.name,
        "fps": fps,
        "total_frames": total_frames,
        "duration": timing["duration"],
        "total_dialogues": len(entries),
        "max_chars_per_line": max_chars_per_line,
        "target_cps": target_cps,
        "maximum_cps": maximum_cps,
        "timeline_sha256": timing["timeline_sha256"],
        "manifest_sha256": timing["manifest_sha256"],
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

    for key in (
        "total_segments",
        "verified_segments",
        "fallback_segments",
        "visible_segments",
        "invalid_layouts",
        "review_required_segments"
    ):

        segmentation[key] = sum(
            entry[key] for entry in entries
        )

    segmentation["review_required_dialogues"] = sum(
        entry["review_required"]
        for entry in entries
    )

    segmentation["validated_words"] = sum(
        entry["validation"]["validated_words"]
        for entry in entries
    )

    return {
        "timing": timing,
        "segmentation": segmentation
    }


def build_presentation_styling(
    episode_directory,
    synchronization_report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    episode = Path(episode_directory).resolve()

    protected = snapshot_episode(episode)

    result = build_presentation_segmentation(
        episode,
        synchronization_report,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    timing = result["timing"]
    segmentation = result["segmentation"]

    original_timing = deepcopy(timing)
    original_segmentation = deepcopy(segmentation)

    timeline = read_json(
        episode / "audio/timeline.json"
    )

    styling = build_episode_subtitle_styling(
        timing,
        segmentation,
        timeline,
        style_name=style,
        language=language,
        width=width,
        height=height
    )

    if styling["status"] != "PASSED":
        raise ValueError("Presentation styling failed")

    if len(styling["entries"]) != timing["total_dialogues"]:
        raise ValueError("Incomplete styling coverage")

    validated_segments = 0
    validated_highlights = 0

    for index, entry in enumerate(styling["entries"]):

        source = timing["entries"][index]

        expected = segmentation["entries"][index]

        if entry["index"] != index:
            raise ValueError("Invalid styled dialogue sequence")

        if entry["audio_sha256"] != source["audio_sha256"]:
            raise ValueError("Styled audio fingerprint mismatch")

        if len(entry["segments"]) != len(expected["segments"]):
            raise ValueError("Styled segment count mismatch")

        for segment, original in zip(
            entry["segments"],
            expected["segments"]
        ):

            for key in (
                "index",
                "formatted_text",
                "start_frame",
                "end_frame_exclusive"
            ):

                if segment[key] != original[key]:
                    raise ValueError(
                        f"Styled segment modified: {key}"
                    )

            validation = validate_highlight_identity(
                source,
                segment
            )

            validated_segments += 1

            validated_highlights += validation["validated_words"]

    if timing != original_timing:
        raise RuntimeError("Presentation timing modified")

    if segmentation != original_segmentation:
        raise RuntimeError("Segmentation report modified")

    if snapshot_episode(episode) != protected:
        raise RuntimeError("Production files modified")

    return {
        "schema_version": "1.0",
        "episode": episode.name,
        "subtitle_mode": timing["subtitle_mode"],
        "style": style,
        "timing": timing,
        "segmentation": segmentation,
        "styling": styling,
        "validated_segments": validated_segments,
        "validated_highlights": validated_highlights,
        "protected_files": len(protected),
        "production_files_modified": False,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }
