from copy import deepcopy

from subtitle_text_engine import resolve_subtitle_text


SUPPORTED_MODES = {
    "english",
    "hindi",
    "hinglish"
}


def resolve_priority_subtitle(
    line,
    language,
    mode,
    automatic_text=None
):

    if language not in {"en", "hi"}:
        raise ValueError("Unsupported language")

    if mode not in SUPPORTED_MODES:
        raise ValueError("Unsupported subtitle mode")

    if language == "en" and mode != "english":
        raise ValueError("English language mode mismatch")

    if language == "hi" and mode == "english":
        raise ValueError("Hindi language mode mismatch")

    spoken = line["text"]

    if not isinstance(spoken, str) or not spoken.strip():
        raise ValueError("Invalid spoken dialogue")

    manual = False

    if mode in {"english", "hindi"}:

        display = spoken
        source = "original_dialogue"

    elif "subtitle_text" in line:

        display = resolve_subtitle_text(
            line,
            language
        )

        source = "manual_override"
        manual = True

    else:

        if automatic_text is None:
            raise ValueError(
                "Automatic Hinglish subtitle required"
            )

        display = resolve_subtitle_text(
            {
                "text": spoken,
                "subtitle_text": automatic_text
            },
            language
        )

        source = "automatic_hinglish"

    if any(char in display for char in ("{", "}", "\\")):
        raise ValueError("Unsafe ASS subtitle characters")

    if any(ord(char) < 32 for char in display):
        raise ValueError("Invalid subtitle control character")

    return {
        "speaker": line["speaker"],
        "spoken_text": spoken,
        "subtitle_text": display,
        "language": language,
        "subtitle_mode": mode,
        "subtitle_source": source,
        "manual_override": manual,
        "spoken_text_preserved": True,
        "word_correspondence_verified": False,
        "word_highlighting_allowed": False,
        "review_required": True,
        "production_ready": False,
        "status": "PASSED"
    }


def resolve_episode_subtitles(
    story,
    timeline,
    language,
    mode,
    automatic_subtitles=None
):

    original_story = deepcopy(story)
    original_timeline = deepcopy(timeline)

    dialogues = story["dialogue"]

    if not dialogues:
        raise ValueError("Empty dialogue")

    if len(dialogues) != len(timeline):
        raise ValueError("Dialogue count mismatch")

    if automatic_subtitles is not None:

        if len(automatic_subtitles) != len(dialogues):
            raise ValueError(
                "Automatic subtitle count mismatch"
            )

    entries = []

    for index, (line, timing) in enumerate(
        zip(dialogues, timeline)
    ):

        if timing["index"] != index:
            raise ValueError("Dialogue index mismatch")

        for key in ("speaker", "text", "emotion"):

            if line[key] != timing[key]:
                raise ValueError(
                    f"Dialogue mismatch: {index}, {key}"
                )

        automatic = (
            automatic_subtitles[index]
            if automatic_subtitles is not None
            else None
        )

        result = resolve_priority_subtitle(
            line,
            language,
            mode,
            automatic_text=automatic
        )

        entries.append({
            "index": index,
            **result
        })

    if story != original_story:
        raise RuntimeError("Story was modified")

    if timeline != original_timeline:
        raise RuntimeError("Timeline was modified")

    return {
        "schema_version": "1.0",
        "language": language,
        "subtitle_mode": mode,
        "total_dialogues": len(entries),
        "manual_overrides": sum(
            entry["manual_override"]
            for entry in entries
        ),
        "automatic_subtitles": sum(
            entry["subtitle_source"] == "automatic_hinglish"
            for entry in entries
        ),
        "original_subtitles": sum(
            entry["subtitle_source"] == "original_dialogue"
            for entry in entries
        ),
        "word_highlighting_allowed": False,
        "story_preserved": True,
        "timeline_preserved": True,
        "production_ready": False,
        "entries": entries,
        "status": "PASSED"
    }
