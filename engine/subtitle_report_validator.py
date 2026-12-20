from subtitle_text_engine import (
    resolve_subtitle_text,
    format_subtitle
)


def validate_subtitle_report(story, report, language):

    dialogue = story["dialogue"]
    entries = report["entries"]

    if len(entries) != len(dialogue):
        raise ValueError("Subtitle count mismatch")

    previous_end = 0

    for index, (line, entry) in enumerate(
        zip(dialogue, entries), 1
    ):

        expected = resolve_subtitle_text(line, language)

        actual = entry.get(
            "subtitle_text",
            entry["text"]
        )

        if entry["index"] != index:
            raise ValueError("Subtitle index mismatch")

        if entry["speaker"] != line["speaker"]:
            raise ValueError("Subtitle speaker mismatch")

        if entry["text"] != line["text"]:
            raise ValueError("Original dialogue mismatch")

        if actual != expected:
            raise ValueError("Subtitle text mismatch")

        format_subtitle(actual)

        if not previous_end <= entry["start"] < entry["end"]:
            raise ValueError("Invalid subtitle timing")

        previous_end = entry["end"]

    if previous_end > report["summary"]["duration"] + 0.001:
        raise ValueError("Subtitle exceeds video duration")

    if report["summary"]["failed"] != 0:
        raise ValueError("Subtitle generation failed")

    return True
