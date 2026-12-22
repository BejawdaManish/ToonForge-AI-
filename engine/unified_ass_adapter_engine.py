from copy import deepcopy

from subtitle_ass_render_engine import (
    build_ass_document
)

from subtitle_dependency_fingerprint_engine import (
    canonical_sha256
)


def adapt_unified_ass_report(report):

    original = deepcopy(report)

    if report["report_type"] != "unified_subtitle_preview":
        raise ValueError("Unsupported subtitle report")

    if report["status"] != "PASSED":
        raise ValueError("Subtitle validation failed")

    if report["production_ready"] is not False:
        raise ValueError("Unexpected production approval")

    if report["render_verified"] is not False:
        raise ValueError("Unexpected render approval")

    summary = report["summary"]
    configuration = report["configuration"]

    width, height = summary["resolution"]

    fps = summary["fps"]
    total_frames = summary["frames"]

    if not configuration["unified_pipeline_supported"]:
        raise ValueError("Unsupported unified configuration")

    if (width, height) != (
        configuration["width"],
        configuration["height"]
    ):
        raise ValueError("Resolution mismatch")

    if fps != configuration["fps"]:
        raise ValueError("FPS mismatch")

    if summary["failed"] != 0:
        raise ValueError("Failed subtitle checks")

    if summary["invalid_layouts"] != 0:
        raise ValueError("Invalid subtitle layouts")

    if summary["overlapping_subtitles"] != 0:
        raise ValueError("Overlapping subtitles")

    if len(report["entries"]) != summary["total_dialogues"]:
        raise ValueError("Dialogue count mismatch")

    entries = []

    previous_end = 0
    total_segments = 0
    total_highlights = 0
    subtitle_frames = 0
    highlighted_frames = 0

    for index, entry in enumerate(report["entries"]):

        if entry["index"] != index + 1:
            raise ValueError("Invalid dialogue index")

        if entry["dialogue_index"] != index:
            raise ValueError("Invalid source dialogue index")

        if entry["production_ready"] is not False:
            raise ValueError("Unexpected dialogue approval")

        if len(entry["segments"]) != entry["segment_count"]:
            raise ValueError("Segment count mismatch")

        if not entry["segments"]:
            raise ValueError("Missing subtitle segments")

        segments = []

        for segment_index, segment in enumerate(
            entry["segments"]
        ):

            if segment["index"] != segment_index:
                raise ValueError("Invalid segment index")

            if segment["production_ready"] is not False:
                raise ValueError("Unexpected segment approval")

            if not segment["positioning"]["layout_valid"]:
                raise ValueError("Invalid segment layout")

            if not segment["positioning"]["inside_safe_zone"]:
                raise ValueError("Unsafe subtitle position")

            identity = segment["identity_validation"]

            if identity["status"] != "PASSED":
                raise ValueError("Word identity validation failed")

            if identity["verified_word_identity"] is not True:
                raise ValueError("Unverified word identity")

            start = segment["start_frame"]
            end = segment["end_frame_exclusive"]

            if type(start) is not int or type(end) is not int:
                raise ValueError("Invalid frame type")

            if not previous_end <= start < end <= total_frames:
                raise ValueError("Invalid segment frame range")

            if not (
                entry["start_frame"]
                <= start
                < end
                <= entry["end_frame_exclusive"]
            ):
                raise ValueError("Segment outside dialogue")

            if not segment["formatted_text"].strip():
                raise ValueError("Empty subtitle segment")

            highlights = segment["highlighting"]["highlights"]

            if highlights and not entry["word_level_enabled"]:
                raise ValueError("Unverified word highlighting")

            previous_highlight_end = start

            for highlight in highlights:

                first = highlight["start_frame"]
                last = highlight["end_frame_exclusive"]

                if not (
                    previous_highlight_end
                    <= first
                    < last
                    <= end
                ):
                    raise ValueError("Invalid highlight timing")

                highlighted_frames += last - first

                previous_highlight_end = last

            total_highlights += len(highlights)
            total_segments += 1
            subtitle_frames += end - start

            previous_end = end

            segments.append(deepcopy(segment))

        reconstructed = " ".join(
            " ".join(segment["formatted_text"].split())
            for segment in segments
        )

        expected = " ".join(
            entry["subtitle_text"].split()
        )

        if reconstructed != expected:
            raise ValueError("Subtitle text changed")

        adapted = deepcopy(entry)
        adapted["index"] = index
        adapted["segments"] = segments

        entries.append(adapted)

    if total_segments != summary["total_segments"]:
        raise ValueError("Total segment count mismatch")

    if total_highlights != summary["highlighted_words"]:
        raise ValueError("Total highlight count mismatch")

    if report != original:
        raise RuntimeError("Source report modified")

    return {
        "schema_version": "1.0",
        "episode": report["episode"],
        "language": report["language"],
        "style_name": report["style_name"],
        "width": width,
        "height": height,
        "fps": fps,
        "total_frames": total_frames,
        "total_dialogues": len(entries),
        "total_segments": total_segments,
        "total_highlights": total_highlights,
        "subtitle_frames": subtitle_frames,
        "highlighted_frames": highlighted_frames,
        "invalid_layouts": 0,
        "entries": entries,
        "source_report_sha256": canonical_sha256(report),
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }


def build_unified_ass_document(report):

    original = deepcopy(report)

    adapted = adapt_unified_ass_report(report)

    result = build_ass_document(adapted)

    if result["styles"] != adapted["total_segments"]:
        raise ValueError("ASS style count mismatch")

    if result["subtitle_frames"] != adapted["subtitle_frames"]:
        raise ValueError("ASS subtitle frame mismatch")

    if result["highlighted_frames"] != adapted["highlighted_frames"]:
        raise ValueError("ASS highlight frame mismatch")

    if result["events"] <= 0:
        raise ValueError("Missing ASS events")

    document = result["document"]

    if "[Script Info]" not in document:
        raise ValueError("Missing ASS header")

    if "[Events]" not in document:
        raise ValueError("Missing ASS events section")

    if report != original:
        raise RuntimeError("Unified report modified")

    return {
        **result,
        "episode": adapted["episode"],
        "style_name": adapted["style_name"],
        "total_dialogues": adapted["total_dialogues"],
        "total_segments": adapted["total_segments"],
        "total_highlights": adapted["total_highlights"],
        "source_report_sha256": adapted[
            "source_report_sha256"
        ],
        "ass_document_sha256": canonical_sha256(document),
        "source_report_preserved": True,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }
