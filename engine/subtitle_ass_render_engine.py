import re
import math

from pathlib import Path

from subtitle_animation_effect_engine import (
    evaluate_subtitle_animation
)


def frame_to_ass_time(frame, fps):

    if type(frame) is not int or frame < 0:
        raise ValueError("Invalid frame")

    if fps not in (24, 30, 60):
        raise ValueError("Invalid FPS")

    ticks = frame * 100 // fps

    hours, ticks = divmod(ticks, 360000)
    minutes, ticks = divmod(ticks, 6000)
    seconds, centiseconds = divmod(ticks, 100)

    return (
        f"{hours}:{minutes:02d}:"
        f"{seconds:02d}.{centiseconds:02d}"
    )


def ass_color(color):

    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError("Invalid subtitle color")

    return (
        "&H"
        + color[5:7]
        + color[3:5]
        + color[1:3]
        + "&"
    ).upper()


def escape_ass_text(text):

    if not isinstance(text, str):
        raise ValueError("Invalid subtitle text")

    if any(char in text for char in ("{", "}", "\\")):
        raise ValueError("Unsupported ASS control character")

    return text.replace("\n", r"\N")


def build_highlighted_text(segment, frame):

    text = segment["formatted_text"]
    style = segment["style"]

    matches = [
        item
        for item in segment["highlighting"]["highlights"]
        if item["start_frame"]
        <= frame
        < item["end_frame_exclusive"]
    ]

    if len(matches) > 1:
        raise ValueError("Overlapping active words")

    if not matches:
        return escape_ass_text(text)

    highlight = matches[0]

    words = list(re.finditer(r"\S+", text))

    index = highlight["segment_word_index"]

    if not 0 <= index < len(words):
        raise ValueError("Invalid highlighted word index")

    match = words[index]

    if match.group() != highlight["word"]:
        raise ValueError("Highlighted word mismatch")

    primary = ass_color(style["primary_color"])
    active = ass_color(highlight["color"])

    return (
        escape_ass_text(text[:match.start()])
        + r"{\1c" + active + "}"
        + escape_ass_text(match.group())
        + r"{\1c" + primary + "}"
        + escape_ass_text(text[match.end():])
    )


def build_frame_payload(segment, frame):

    style = segment["style"]

    animation = evaluate_subtitle_animation(
        segment["animation"],
        frame
    )

    if not animation["visible"]:
        raise ValueError("Frame outside subtitle interval")

    scale = animation["scale"]

    alpha = round(
        255 * (1 - animation["opacity"])
    )

    tags = (
        r"\an2"
        + rf"\pos({style['position_x']},{style['position_y']})"
        + rf"\fscx{scale:.4f}"
        + rf"\fscy{scale:.4f}"
        + rf"\alpha&H{alpha:02X}&"
        + r"\q2"
    )

    return (
        "{" + tags + "}"
        + build_highlighted_text(segment, frame)
    )


def build_ass_document(report):

    if report.get("status") != "PASSED":
        raise ValueError("Invalid styling report")

    if report.get("production_ready") is not False:
        raise ValueError("Unexpected production approval")

    if report["invalid_layouts"] != 0:
        raise ValueError("Unresolved subtitle layouts")

    fps = report["fps"]

    width = report["width"]
    height = report["height"]

    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "Collisions: Normal",
        "",
        "[V4+ Styles]",
        (
            "Format: Name, Fontname, Fontsize, "
            "PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, "
            "BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, "
            "MarginV, Encoding"
        )
    ]

    styles = []
    events = []

    total_frames = 0
    highlighted_frames = 0

    previous_end = 0

    for entry in report["entries"]:

        for segment in entry["segments"]:

            style = segment["style"]

            name = (
                f"D{entry['index']}"
                f"S{segment['index']}"
            )

            bold = -1 if style["bold"] else 0

            fields = [
                name,
                style["font_name"],
                str(style["font_size"]),
                style["primary_ass_color"],
                style["active_ass_color"],
                style["outline_ass_color"],
                "&H00000000",
                str(bold),
                "0", "0", "0",
                "100", "100", "0", "0",
                "1",
                str(style["outline"]),
                str(style["shadow"]),
                "2",
                str(style["margin_left"]),
                str(style["margin_right"]),
                str(style["margin_vertical"]),
                "1"
            ]

            styles.append(
                "Style: " + ",".join(fields)
            )

            start = segment["start_frame"]
            end = segment["end_frame_exclusive"]

            if not (
                previous_end
                <= start
                <= end
                <= report["total_frames"]
            ):
                raise ValueError("Invalid segment interval")

            previous_end = end

            if start == end:
                continue

            current_payload = None
            event_start = start

            def emit(first, last, payload):

                events.append(
                    "Dialogue: 0,"
                    + frame_to_ass_time(first, fps)
                    + ","
                    + frame_to_ass_time(last, fps)
                    + f",{name},,0,0,0,,"
                    + payload
                )

            for frame in range(start, end):

                payload = build_frame_payload(
                    segment,
                    frame
                )

                if current_payload is None:

                    current_payload = payload
                    event_start = frame

                elif payload != current_payload:

                    emit(
                        event_start,
                        frame,
                        current_payload
                    )

                    current_payload = payload
                    event_start = frame

                total_frames += 1

                if any(
                    item["start_frame"]
                    <= frame
                    < item["end_frame_exclusive"]

                    for item in
                    segment["highlighting"]["highlights"]
                ):

                    highlighted_frames += 1

            emit(
                event_start,
                end,
                current_payload
            )

    document = "\n".join(
        header
        + styles
        + [
            "",
            "[Events]",
            (
                "Format: Layer, Start, End, Style, "
                "Name, MarginL, MarginR, MarginV, "
                "Effect, Text"
            )
        ]
        + events
    ) + "\n"

    return {
        "document": document,
        "styles": len(styles),
        "events": len(events),
        "subtitle_frames": total_frames,
        "highlighted_frames": highlighted_frames,
        "render_verified": False,
        "production_ready": False
    }


def export_ass_file(report, destination):

    result = build_ass_document(report)

    path = Path(destination)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    path.write_text(
        result["document"],
        encoding="utf-8-sig"
    )

    return {
        key: value
        for key, value in result.items()
        if key != "document"
    }
