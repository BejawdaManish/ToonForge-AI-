from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

VOICE_DIR = ROOT / "assets" / "voices"


def load_voices(language=None):

    voices = []

    for model in sorted(VOICE_DIR.glob("*.onnx")):

        config = model.with_suffix(".onnx.json")

        voice_language = model.stem.split("_")[0]

        if language and voice_language != language:
            continue

        voices.append({
            "id": model.stem,
            "language": voice_language,
            "backend": "piper",
            "model": str(model),
            "config": str(config),
            "available": (
                model.is_file()
                and config.is_file()
            )
        })

    return voices


def available_voices(language=None):

    return [
        voice
        for voice in load_voices(language)
        if voice["available"]
    ]


def suggest_voice(speaker_index, language):

    voices = available_voices(language)

    preferred = {
        "en": [
            "en_US-ryan-medium",
            "en_US-lessac-medium",
            "en_US-joe-medium",
            "en_US-amy-medium",
            "en_GB-alan-medium"
        ],
        "hi": [
            "hi_IN-pratham-medium",
            "hi_IN-priyamvada-medium"
        ]
    }

    choices = preferred.get(language, [])

    if choices:

        target = choices[speaker_index % len(choices)]

        for voice in voices:

            if voice["id"] == target:
                return target

    if voices:
        return voices[speaker_index % len(voices)]["id"]

    return None
