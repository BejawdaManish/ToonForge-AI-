from copy import deepcopy

from unified_presentation_segmentation_engine import (
    build_presentation_styling
)

from subtitle_highlight_identity_validator import (
    validate_highlight_identity
)


def assemble_unified_subtitle_report(bundle):

    original = deepcopy(bundle)

    if bundle["status"] != "PASSED":
        raise ValueError("Invalid presentation bundle")

    if bundle["production_ready"] is not False:
        raise ValueError("Unexpected production approval")

    timing = bundle["timing"]
    segmentation = bundle["segmentation"]
    styling = bundle["styling"]

    reports = (timing, segmentation, styling)

    for report in reports:

        if report["status"] != "PASSED":
            raise ValueError("Invalid component report")

        if report["production_ready"] is not False:
            raise ValueError("Unexpected component approval")

        for key in (
            "episode",
            "fps",
            "total_frames",
            "total_dialogues",
            "timeline_sha256",
            "manifest_sha256"
        ):

            if report[key] != timing[key]:
                raise ValueError(
                    f"Component mismatch: {key}"
                )

        if len(report["entries"]) != timing["total_dialogues"]:
            raise ValueError("Incomplete dialogue coverage")

    entries = []

    previous_end = 0
    previous_frame = 0

    total_segments = 0
    total_highlights = 0

    for index, (source, segmented, styled) in enumerate(
        zip(
            timing["entries"],
            segmentation["entries"],
            styling["entries"]
        )
    ):

        for component in (source, segmented, styled):

            if component["index"] != index:
                raise ValueError("Dialogue index mismatch")

            if component["speaker"] != source["speaker"]:
                raise ValueError("Speaker mismatch")

            if component["audio_sha256"] != source["audio_sha256"]:
                raise ValueError("Audio identity mismatch")

            if component["production_ready"] is not False:
                raise ValueError("Unexpected dialogue approval")

        if source["presentation_validation"]["valid"] is not True:
            raise ValueError("Invalid presentation timing")

        if segmented["validation"]["valid"] is not True:
            raise ValueError("Invalid segmentation")

        expected = " ".join(source["subtitle"].split())

        if segmented["normalized_text"] != expected:
            raise ValueError("Segmentation text mismatch")

        if styled["subtitle"] != expected:
            raise ValueError("Styling text mismatch")

        if source["start"] < previous_end:
            raise ValueError("Overlapping dialogue timing")

        if source["end"] <= source["start"]:
            raise ValueError("Invalid dialogue duration")

        if source["end"] > timing["duration"] + 0.000002:
            raise ValueError("Dialogue exceeds episode")

        if len(segmented["segments"]) != len(styled["segments"]):
            raise ValueError("Segment count mismatch")

        segments = []

        for segment_index, (base, rendered) in enumerate(
            zip(
                segmented["segments"],
                styled["segments"]
            )
        ):

            if base["index"] != segment_index:
                raise ValueError("Invalid segment sequence")

            for key in (
                "index",
                "formatted_text",
                "start_frame",
                "end_frame_exclusive"
            ):

                if base[key] != rendered[key]:
                    raise ValueError(
                        f"Styled segment mismatch: {key}"
                    )

            if rendered["production_ready"] is not False:
                raise ValueError("Unexpected segment approval")

            if rendered["start_frame"] < previous_frame:
                raise ValueError("Overlapping segment frames")

            if rendered["end_frame_exclusive"] > timing["total_frames"]:
                raise ValueError("Segment exceeds video")

            if rendered["start_frame"] < source["start_frame"]:
                raise ValueError("Segment before dialogue")

            if rendered["end_frame_exclusive"] > source["end_frame_exclusive"]:
                raise ValueError("Segment exceeds dialogue")

            validation = validate_highlight_identity(
                source,
                rendered
            )

            segments.append({
                **deepcopy(rendered),
                "text": base["text"],
                "start": base["start"],
                "end": base["end"],
                "duration": base["duration"],
                "timing_source": base["timing_source"],
                "identity_validation": validation
            })

            total_highlights += validation["validated_words"]

            previous_frame = rendered["end_frame_exclusive"]

        reconstructed = " ".join(
            " ".join(segment["formatted_text"].split())
            for segment in segments
        )

        if reconstructed != expected:
            raise ValueError("Incomplete subtitle text coverage")

        if not source["word_level_enabled"]:

            if len(segments) != 1:
                raise ValueError("Unsafe fallback segmentation")

            if segments[0]["highlighting"]["highlights"]:
                raise ValueError("Unverified highlighting")

        entries.append({
            "index": index + 1,
            "dialogue_index": index,
            "speaker": source["speaker"],
            "text": source["source"],
            "subtitle_text": source["subtitle"],
            "subtitle_source": source["subtitle_source"],
            "manual_override": source["manual_override"],
            "audio_sha256": source["audio_sha256"],
            "start": source["start"],
            "end": source["end"],
            "duration": source["duration"],
            "start_frame": source["start_frame"],
            "end_frame_exclusive": source["end_frame_exclusive"],
            "timing_mode": source["timing_mode"],
            "word_level_enabled": source["word_level_enabled"],
            "segment_count": len(segments),
            "segments": segments,
            "review_required": (
                source["review_required"]
                or segmented["review_required"]
                or styled["review_required"]
            ),
            "production_ready": False
        })

        previous_end = source["end"]

        total_segments += len(segments)

    if total_segments != segmentation["total_segments"]:
        raise ValueError("Incorrect total segment count")

    if total_highlights != styling["highlighted_words"]:
        raise ValueError("Incorrect total highlight count")

    if bundle != original:
        raise RuntimeError("Source bundle modified")

    return {
        "schema_version": "1.0",
        "report_type": "unified_subtitle_preview",
        "episode": timing["episode"],
        "language": timing["language"],
        "subtitle_mode": timing["subtitle_mode"],
        "style_name": styling["style_name"],
        "configuration": deepcopy(timing["configuration"]),
        "timeline_sha256": timing["timeline_sha256"],
        "manifest_sha256": timing["manifest_sha256"],
        "summary": {
            "subtitles": len(entries),
            "total_dialogues": len(entries),
            "total_segments": total_segments,
            "manual_subtitles": timing["manual_subtitles"],
            "automatic_subtitles": timing["automatic_subtitles"],
            "original_subtitles": timing["original_subtitles"],
            "word_level_dialogues": timing["word_level_dialogues"],
            "fallback_dialogues": timing["fallback_dialogues"],
            "highlighted_words": total_highlights,
            "timing_checks": len(entries),
            "overlapping_subtitles": 0,
            "frames": timing["total_frames"],
            "fps": timing["fps"],
            "resolution": [
                styling["width"],
                styling["height"]
            ],
            "duration": timing["duration"],
            "invalid_layouts": styling["invalid_layouts"],
            "review_required_dialogues": sum(
                entry["review_required"]
                for entry in entries
            ),
            "failed": 0
        },
        "entries": entries,
        "protected_files": bundle["protected_files"],
        "source_bundle_preserved": True,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }


def build_unified_subtitle_report(
    episode_directory,
    synchronization_report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    bundle = build_presentation_styling(
        episode_directory,
        synchronization_report,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    return assemble_unified_subtitle_report(bundle)
