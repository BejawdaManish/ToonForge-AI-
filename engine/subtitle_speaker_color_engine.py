from copy import deepcopy

from subtitle_style_preset_engine import (
    get_subtitle_style,
    rgb_to_ass
)


SPEAKER_PALETTE = (
    "#67E8F9",
    "#FFD54F",
    "#A7F3A0",
    "#F9A8D4",
    "#C4B5FD",
    "#FDBA74",
    "#93C5FD",
    "#FCA5A5",
    "#D9F99D",
    "#F0ABFC",
    "#99F6E4"
)


def build_speaker_palette(speakers, custom_colors=None):

    if not isinstance(speakers, (list, tuple)):
        raise ValueError("Invalid speaker collection")

    if not speakers:
        raise ValueError("No speakers provided")

    unique = []

    for speaker in speakers:

        if not isinstance(speaker, str):
            raise ValueError("Invalid speaker type")

        if not speaker.strip():
            raise ValueError("Empty speaker name")

        if speaker != speaker.strip():
            raise ValueError("Invalid speaker whitespace")

        if speaker not in unique:
            unique.append(speaker)

    if len(unique) > len(SPEAKER_PALETTE):
        raise ValueError("Speaker palette capacity exceeded")

    if custom_colors is None:
        custom_colors = {}

    if not isinstance(custom_colors, dict):
        raise ValueError("Invalid custom colors")

    reserved = {}

    for speaker, color in custom_colors.items():

        if speaker not in unique:
            raise ValueError("Unknown custom color speaker")

        rgb_to_ass(color)

        reserved[speaker] = color.upper()

    if len(set(reserved.values())) != len(reserved):
        raise ValueError("Duplicate custom speaker colors")

    used = set(reserved.values())

    mapping = {}

    for speaker in unique:

        if speaker in reserved:

            color = reserved[speaker]

        else:

            color = next(
                (
                    candidate
                    for candidate in SPEAKER_PALETTE
                    if candidate not in used
                ),
                None
            )

            if color is None:
                raise ValueError("No unique speaker color available")

        used.add(color)

        mapping[speaker] = {
            "speaker": speaker,
            "color": color,
            "ass_color": rgb_to_ass(color),
            "source": (
                "custom"
                if speaker in reserved
                else "default_palette"
            )
        }

    return {
        "speakers": unique,
        "speaker_count": len(unique),
        "colors": mapping,
        "unique_colors": len(used) == len(unique),
        "palette_capacity": len(SPEAKER_PALETTE),
        "production_ready": False
    }


def resolve_speaker_style(style, speaker, palette):

    if not isinstance(style, dict):
        raise ValueError("Invalid subtitle style")

    if speaker not in palette["colors"]:
        raise ValueError("Unknown speaker")

    if style.get("production_ready") is not False:
        raise ValueError("Unexpected production approval")

    result = deepcopy(style)

    color = palette["colors"][speaker]["color"]

    result["speaker"] = speaker

    result["speaker_color_enabled"] = (
        style["speaker_colors"] is True
    )

    result["speaker_assigned_color"] = color

    if result["speaker_color_enabled"]:

        result["primary_color"] = color

        result["primary_ass_color"] = rgb_to_ass(color)

    result["rendered"] = False
    result["production_ready"] = False

    return result


def build_episode_speaker_styles(
    dialogues,
    style_name="speaker",
    language="hi",
    custom_colors=None
):

    if not isinstance(dialogues, list) or not dialogues:
        raise ValueError("Invalid dialogue collection")

    speakers = []

    for index, dialogue in enumerate(dialogues):

        if type(dialogue.get("index")) is not int:
            raise ValueError("Invalid dialogue index")

        if dialogue["index"] != index:
            raise ValueError("Invalid dialogue sequence")

        speakers.append(dialogue["speaker"])

    palette = build_speaker_palette(
        speakers,
        custom_colors
    )

    entries = []

    for dialogue in dialogues:

        text = dialogue["normalized_text"]

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Invalid subtitle text")

        style = get_subtitle_style(
            style_name,
            language=language,
            subtitle_text=text
        )

        resolved = resolve_speaker_style(
            style,
            dialogue["speaker"],
            palette
        )

        entries.append({
            "index": dialogue["index"],
            "speaker": dialogue["speaker"],
            "subtitle": text,
            "style": resolved,
            "production_ready": False
        })

    return {
        "style_name": entries[0]["style"]["name"],
        "total_dialogues": len(entries),
        "total_speakers": palette["speaker_count"],
        "palette": palette,
        "speaker_colored_dialogues": sum(
            entry["style"]["speaker_color_enabled"]
            for entry in entries
        ),
        "entries": entries,
        "rendered": False,
        "production_ready": False,
        "status": "PASSED"
    }
