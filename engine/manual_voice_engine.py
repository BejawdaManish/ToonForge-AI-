from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

VOICE_DIR = ROOT / "assets" / "voices"

INDIC_VOICES = {
    "Aman", "Rohit", "Rani", "Divya"
}


def available_piper_voices(language):

    prefix = {
        "en": "en_",
        "hi": "hi_"
    }.get(language)

    if prefix is None:
        raise ValueError("Unsupported language")

    return {
        path.stem
        for path in VOICE_DIR.glob("*.onnx")
        if path.name.startswith(prefix)
        and path.with_suffix(".onnx.json").is_file()
    }


def resolve_manual_voices(story, language, backend):

    if language not in ("en", "hi"):
        raise ValueError("Unsupported language")

    if backend not in ("piper", "indic-parler"):
        raise ValueError("Unsupported voice backend")

    if backend == "indic-parler" and language != "hi":
        raise ValueError("Indic Parler requires Hindi")

    assignments = story.get("voices")

    if assignments is None:
        return None

    if not isinstance(assignments, dict):
        raise ValueError("Invalid voice mapping")

    if story.get("scene_mode") and language == "en":

        expected = set(story.get("cast", {}))

        if not 1 <= len(expected) <= 5:
            raise ValueError("Invalid character count")

        if not expected <= {"A", "B", "C", "D", "E"}:
            raise ValueError("Invalid character IDs")

        if set(assignments) != expected:
            raise ValueError("All characters require voices")

    elif set(assignments) != {"A", "B"}:
        raise ValueError("Both speakers require voices")

    if backend == "piper":
        allowed = available_piper_voices(language)
    else:
        allowed = INDIC_VOICES

    for speaker, voice in assignments.items():

        if not isinstance(voice, str):
            raise ValueError("Invalid voice ID")

        if voice not in allowed:
            raise ValueError(
                f"Unsupported voice for {speaker}: {voice}"
            )

    if len(set(assignments.values())) != len(assignments):
        raise ValueError("Voices must be distinct")

    return dict(assignments)
