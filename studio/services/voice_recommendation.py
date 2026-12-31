from itertools import permutations

from .voice_registry import available_voices


VOICE_PREFERENCES = {
    "en": {
        "male": [
            "en_US-ryan-medium",
            "en_US-joe-medium",
            "en_GB-alan-medium"
        ],
        "female": [
            "en_US-lessac-medium",
            "en_US-amy-medium"
        ]
    },
    "hi": {
        "male": ["hi_IN-pratham-medium"],
        "female": ["hi_IN-priyamvada-medium"]
    }
}

INDIC_PREFERENCES = {
    "male": ["Aman", "Rohit"],
    "female": ["Rani", "Divya"]
}


KOKORO_PREFERENCES = {
    "male": [
        "am_adam",
        "am_michael",
        "am_fenrir"
    ],
    "female": [
        "af_bella",
        "af_heart"
    ]
}

KOKORO_VOICE_IDS = [
    "am_adam",
    "am_michael",
    "am_fenrir",
    "af_bella",
    "af_heart"
]


def recommend_voices(
    speakers,
    language,
    backend="piper",
    voices=None
):

    if not 1 <= len(speakers) <= 5:
        raise ValueError("Expected one to five speakers")

    if len({s["id"] for s in speakers}) != len(speakers):
        raise ValueError("Duplicate speaker IDs")

    if language not in ("en", "hi"):
        raise ValueError("Unsupported language")

    if backend == "indic-parler":

        if language != "hi":
            raise ValueError("Indic Parler requires Hindi")

        preferences = INDIC_PREFERENCES

        voice_ids = ["Aman", "Rohit", "Rani", "Divya"]

    elif backend == "kokoro":

        if language != "en":
            raise ValueError("Kokoro requires English")

        preferences = KOKORO_PREFERENCES
        voice_ids = list(KOKORO_VOICE_IDS)

    elif backend == "piper":

        preferences = VOICE_PREFERENCES[language]

        if voices is None:
            voices = available_voices(language)

        voice_ids = [
            voice["id"]
            for voice in voices
            if voice.get("available", True)
            and voice.get("language") == language
        ]

    else:
        raise ValueError("Unsupported voice backend")

    voice_ids = sorted(set(voice_ids))

    if len(voice_ids) < len(speakers):
        raise ValueError("Insufficient compatible voices")

    def score(speaker, voice_id, index):

        preference = speaker.get(
            "voice_gender", ""
        ).casefold()

        if preference in preferences:

            preferred = preferences[preference]

            if voice_id in preferred:
                return 100 - preferred.index(voice_id)

            return 0

        default = ["male", "female"][index % 2]

        preferred = preferences[default]

        if voice_id in preferred:
            return 10 - preferred.index(voice_id)

        return 0

    selected = max(
        permutations(voice_ids, len(speakers)),
        key=lambda ids: sum(
            score(speaker, voice_id, index)
            for index, (speaker, voice_id)
            in enumerate(zip(speakers, ids))
        )
    )

    return {
        speaker["id"]: {
            "voice_model": voice_id,
            "voice_backend": backend,
            "language": language,
            "score": score(speaker, voice_id, index)
        }
        for index, (speaker, voice_id)
        in enumerate(zip(speakers, selected))
    }
