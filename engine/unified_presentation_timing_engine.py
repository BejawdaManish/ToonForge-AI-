import json

from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from unified_subtitle_config_engine import (
    resolve_subtitle_configuration
)

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)

from subtitle_priority_engine import (
    resolve_episode_subtitles
)

from protected_hinglish_engine import (
    generate_protected_hinglish
)

from manual_subtitle_correspondence_engine import (
    transfer_manual_word_timings
)

from subtitle_frame_timing_engine import (
    convert_subtitle_to_frames
)


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def snapshot_episode(episode):

    return {
        str(path.relative_to(episode)): audio_sha256(path)

        for path in episode.rglob("*")
        if path.is_file()
    }


def adapt_presentation_timing(
    upstream,
    presentation,
    timeline,
    fps,
    total_frames
):

    if upstream["index"] != presentation["index"]:
        raise ValueError("Subtitle index mismatch")

    if upstream["speaker"] != presentation["speaker"]:
        raise ValueError("Subtitle speaker mismatch")

    if upstream["source"] != presentation["spoken_text"]:
        raise ValueError("Spoken dialogue mismatch")

    if upstream["source"] != timeline["text"]:
        raise ValueError("Timeline dialogue mismatch")

    if upstream["index"] != timeline["index"]:
        raise ValueError("Timeline index mismatch")

    if upstream["speaker"] != timeline["speaker"]:
        raise ValueError("Timeline speaker mismatch")

    if upstream["validation"]["valid"] is not True:
        raise ValueError("Invalid upstream timing")

    if upstream["production_ready"] is not False:
        raise ValueError("Unexpected upstream approval")

    original = deepcopy(upstream)

    display = presentation["subtitle_text"]

    verified = (
        upstream["word_level_enabled"] is True
        and upstream["frame_timing_valid"] is True
        and upstream["timing_mode"] == "verified_word_level"
    )

    transfer = transfer_manual_word_timings(
        upstream["subtitle"],
        display,
        upstream["timed_words"],
        verified_timing=verified
    )

    candidate = deepcopy(upstream)

    # Original validation and grouping belong to
    # the upstream subtitle, not the presentation.

    candidate.pop("validation", None)
    candidate.pop("grouping", None)

    candidate["subtitle"] = display

    candidate["timed_words"] = transfer["timed_words"]

    candidate["timed_word_count"] = len(
        candidate["timed_words"]
    )

    candidate["word_level_enabled"] = (
        transfer["timing_transferred"]
    )

    candidate["dialogue_level_enabled"] = True

    candidate["review_required"] = (
        upstream["review_required"]
        or presentation["review_required"]
        or transfer["review_required"]
    )

    if not transfer["timing_transferred"]:

        candidate["timing_mode"] = (
            "dialogue_level_fallback"
        )

        candidate["timing_source"] = (
            "dialogue_timeline"
        )

        candidate["fallback_reason"] = transfer["reason"]

        candidate["review_required"] = True

        candidate["start"] = timeline["start"]

        candidate["end"] = timeline["end"]

        candidate["duration"] = round(
            candidate["end"] - candidate["start"],
            6
        )

    framed = convert_subtitle_to_frames(
        candidate,
        fps=fps,
        total_frames=total_frames
    )

    if framed["audio_sha256"] != upstream["audio_sha256"]:
        raise ValueError("Audio fingerprint modified")

    if framed["subtitle"] != display:
        raise ValueError("Presentation text modified")

    if transfer["timing_transferred"]:

        if len(framed["frame_words"]) != len(
            upstream["frame_words"]
        ):
            raise ValueError("Transferred word count mismatch")

        reconstructed = " ".join(
            word["subtitle_word"]
            for word in framed["frame_words"]
        )

        if reconstructed != " ".join(display.split()):
            raise ValueError("Presentation reconstruction mismatch")

        for old, new in zip(
            upstream["frame_words"],
            framed["frame_words"]
        ):

            old_values = {
                key: value
                for key, value in old.items()
                if key not in {"word", "subtitle_word"}
            }

            new_values = {
                key: value
                for key, value in new.items()
                if key not in {"word", "subtitle_word"}
            }

            if old_values != new_values:
                raise ValueError("Verified word timing modified")

        for key in (
            "start",
            "end",
            "start_frame",
            "end_frame_exclusive"
        ):

            if framed[key] != upstream[key]:
                raise ValueError("Verified dialogue boundary modified")

    elif framed["frame_words"]:

        raise ValueError("Unexpected fallback word timing")

    if upstream != original:
        raise RuntimeError("Upstream timing modified")

    return {
        **framed,
        "subtitle_source": presentation["subtitle_source"],
        "subtitle_mode": presentation["subtitle_mode"],
        "manual_override": presentation["manual_override"],
        "upstream_subtitle": upstream["subtitle"],
        "upstream_validation": deepcopy(
            upstream["validation"]
        ),
        "presentation_validation": {
            "valid": True,
            "text_preserved": True,
            "audio_identity_preserved": True,
            "verified_word_timing_preserved": True,
            "word_correspondence_verified": (
                transfer["word_correspondence_verified"]
            ),
            "word_highlighting_allowed": (
                transfer["timing_transferred"]
            ),
            "fallback_reason": transfer["reason"],
            "production_ready": False,
            "status": "PASSED"
        },
        "production_ready": False
    }


def build_presentation_timing(
    episode_directory,
    synchronization_report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    episode = Path(episode_directory).resolve()

    if not episode.is_dir():
        raise ValueError("Episode directory not found")

    protected = snapshot_episode(episode)

    original_sync = deepcopy(synchronization_report)

    story = read_json(episode / "story.json")

    timeline = read_json(
        episode / "audio/timeline.json"
    )

    manifest = read_json(
        episode / "audio/audio_manifest.json"
    )

    configuration = resolve_subtitle_configuration(
        story,
        language,
        mode=mode,
        style=style,
        width=width,
        height=height,
        fps=manifest["fps"]
    )

    if not configuration["unified_pipeline_supported"]:
        raise ValueError("Legacy subtitle pipeline required")

    upstream = build_episode_word_timing(
        episode,
        synchronization_report
    )

    original_upstream = deepcopy(upstream)

    automatic = [None] * len(story["dialogue"])

    automatic_reports = []

    resolved_mode = configuration["subtitle_mode"]

    if resolved_mode == "hinglish":

        for index, line in enumerate(story["dialogue"]):

            if "subtitle_text" in line:
                continue

            result = generate_protected_hinglish(
                line["text"],
                use_ai=False
            )

            automatic[index] = result["text"]

            automatic_reports.append({
                "index": index,
                **result
            })

    priority = resolve_episode_subtitles(
        story,
        timeline,
        language=language,
        mode=resolved_mode,
        automatic_subtitles=automatic
    )

    if len(upstream["entries"]) != len(priority["entries"]):
        raise ValueError("Incomplete presentation coverage")

    entries = []

    previous_end = 0

    for index, (source, presentation) in enumerate(
        zip(upstream["entries"], priority["entries"])
    ):

        if source["index"] != index:
            raise ValueError("Invalid dialogue sequence")

        framed = adapt_presentation_timing(
            source,
            presentation,
            timeline[index],
            upstream["fps"],
            upstream["total_frames"]
        )

        audio_path = episode / "audio" / f"line_{index}.wav"

        if audio_sha256(audio_path) != framed["audio_sha256"]:
            raise ValueError("Presentation audio identity mismatch")

        if framed["start_frame"] < previous_end:
            raise ValueError("Overlapping presentation subtitles")

        previous_end = framed["end_frame_exclusive"]

        entries.append(framed)

    if upstream != original_upstream:
        raise RuntimeError("Upstream report modified")

    if synchronization_report != original_sync:
        raise RuntimeError("Synchronization report modified")

    if snapshot_episode(episode) != protected:
        raise RuntimeError("Protected production files modified")

    verified_count = sum(
        entry["word_level_enabled"]
        for entry in entries
    )

    return {
        "schema_version": "1.0",
        "report_type": "presentation_word_timing",
        "episode": episode.name,
        "configuration": configuration,
        "language": language,
        "subtitle_mode": resolved_mode,
        "fps": upstream["fps"],
        "total_frames": upstream["total_frames"],
        "duration": upstream["duration"],
        "total_dialogues": len(entries),
        "manual_subtitles": priority["manual_overrides"],
        "automatic_subtitles": priority["automatic_subtitles"],
        "original_subtitles": priority["original_subtitles"],
        "word_level_dialogues": verified_count,
        "fallback_dialogues": len(entries) - verified_count,
        "total_timed_words": sum(
            entry["frame_word_count"]
            for entry in entries
        ),
        "visible_words": sum(
            entry["visible_word_count"]
            for entry in entries
        ),
        "subframe_words": sum(
            entry["subframe_word_count"]
            for entry in entries
        ),
        "review_required_dialogues": sum(
            entry["review_required"]
            for entry in entries
        ),
        "timeline_sha256": upstream["timeline_sha256"],
        "manifest_sha256": upstream["manifest_sha256"],
        "automatic_transliteration_reports": automatic_reports,
        "upstream_validation": upstream["upstream_validation"],
        "upstream_report_preserved": True,
        "protected_files": len(protected),
        "production_integrity": True,
        "production_ready": False,
        "entries": entries,
        "status": "PASSED"
    }
