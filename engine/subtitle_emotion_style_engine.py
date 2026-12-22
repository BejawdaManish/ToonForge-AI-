from copy import deepcopy

from subtitle_style_preset_engine import rgb_to_ass


EMOTION_COLORS = {
    "neutral": None,
    "happy": "#A7F3A0",
    "sad": "#93C5FD",
    "angry": "#FF7777",
    "surprised": "#FFD740",
    "confused": "#C4B5FD"
}

PUNCHLINE_COLOR = "#FFD54F"


def available_subtitle_emotions():

    return list(EMOTION_COLORS)


def resolve_emotion_style(
    style,
    emotion="neutral",
    punchline=False,
    emotion_enabled=True,
    punchline_enabled=True
):

    if not isinstance(style, dict):
        raise ValueError("Invalid subtitle style")

    if style.get("production_ready") is not False:
        raise ValueError("Unexpected production approval")

    if not isinstance(emotion, str):
        raise ValueError("Invalid emotion type")

    if emotion not in EMOTION_COLORS:
        raise ValueError(f"Unsupported emotion: {emotion}")

    for flag in (
        punchline,
        emotion_enabled,
        punchline_enabled
    ):

        if type(flag) is not bool:
            raise ValueError("Invalid styling flag")

    result = deepcopy(style)

    original_color = style["primary_color"]

    rgb_to_ass(original_color)
    rgb_to_ass(style["active_color"])

    selected_color = original_color

    color_source = (
        "speaker"
        if style.get("speaker_color_enabled") is True
        else "preset"
    )

    emotion_applied = False
    punchline_applied = False

    if punchline and punchline_enabled:

        selected_color = PUNCHLINE_COLOR
        color_source = "punchline"
        punchline_applied = True

    elif emotion_enabled and EMOTION_COLORS[emotion]:

        selected_color = EMOTION_COLORS[emotion]
        color_source = "emotion"
        emotion_applied = True

    result.update({
        "emotion": emotion,
        "punchline": punchline,
        "emotion_enabled": emotion_enabled,
        "punchline_enabled": punchline_enabled,
        "emotion_applied": emotion_applied,
        "punchline_applied": punchline_applied,
        "original_primary_color": original_color,
        "primary_color": selected_color,
        "primary_ass_color": rgb_to_ass(selected_color),
        "color_source": color_source,
        "rendered": False,
        "production_ready": False
    })

    return result


def resolve_punchline_indices(
    total_dialogues,
    explicit_indices=None,
    final_dialogue_fallback=True
):

    if type(total_dialogues) is not int or total_dialogues <= 0:
        raise ValueError("Invalid dialogue count")

    if type(final_dialogue_fallback) is not bool:
        raise ValueError("Invalid fallback flag")

    if explicit_indices is None:

        return {
            "indices": (
                [total_dialogues - 1]
                if final_dialogue_fallback
                else []
            ),
            "source": (
                "final_dialogue_heuristic"
                if final_dialogue_fallback
                else "disabled"
            ),
            "semantic_detection": False
        }

    if not isinstance(explicit_indices, (list, tuple)):
        raise ValueError("Invalid punchline indices")

    indices = []

    for index in explicit_indices:

        if type(index) is not int:
            raise ValueError("Invalid punchline index")

        if not 0 <= index < total_dialogues:
            raise ValueError("Punchline index out of range")

        if index in indices:
            raise ValueError("Duplicate punchline index")

        indices.append(index)

    return {
        "indices": sorted(indices),
        "source": "explicit",
        "semantic_detection": False
    }


def build_episode_emotion_styles(
    speaker_report,
    timeline,
    explicit_punchlines=None,
    emotion_enabled=True,
    punchline_enabled=True,
    final_dialogue_fallback=True
):

    if speaker_report.get("status") != "PASSED":
        raise ValueError("Invalid speaker style report")

    if speaker_report.get("production_ready") is not False:
        raise ValueError("Unexpected production approval")

    if not isinstance(timeline, list) or not timeline:
        raise ValueError("Invalid timeline")

    entries = speaker_report["entries"]

    if len(entries) != len(timeline):
        raise ValueError("Dialogue count mismatch")

    if speaker_report["total_dialogues"] != len(timeline):
        raise ValueError("Report count mismatch")

    punchlines = resolve_punchline_indices(
        len(timeline),
        explicit_indices=explicit_punchlines,
        final_dialogue_fallback=final_dialogue_fallback
    )

    styled_entries = []

    for index, (entry, dialogue) in enumerate(
        zip(entries, timeline)
    ):

        if type(entry["index"]) is not int:
            raise ValueError("Invalid style index")

        if type(dialogue["index"]) is not int:
            raise ValueError("Invalid timeline index")

        if entry["index"] != index or dialogue["index"] != index:
            raise ValueError("Dialogue sequence mismatch")

        if entry["speaker"] != dialogue["speaker"]:
            raise ValueError("Speaker mismatch")

        if entry.get("production_ready") is not False:
            raise ValueError("Unexpected entry approval")

        emotion = dialogue["emotion"]

        styled = resolve_emotion_style(
            entry["style"],
            emotion=emotion,
            punchline=index in punchlines["indices"],
            emotion_enabled=emotion_enabled,
            punchline_enabled=punchline_enabled
        )

        styled_entries.append({
            **deepcopy(entry),
            "emotion": emotion,
            "punchline": styled["punchline"],
            "style": styled,
            "production_ready": False
        })

    return {
        "style_name": speaker_report["style_name"],
        "total_dialogues": len(styled_entries),
        "total_speakers": speaker_report["total_speakers"],
        "punchline_selection": punchlines,
        "emotion_styled_dialogues": sum(
            entry["style"]["emotion_applied"]
            for entry in styled_entries
        ),
        "punchline_styled_dialogues": sum(
            entry["style"]["punchline_applied"]
            for entry in styled_entries
        ),
        "entries": styled_entries,
        "text_preserved": True,
        "timing_modified": False,
        "rendered": False,
        "production_ready": False,
        "status": "PASSED"
    }
