from itertools import permutations

from .speaker_role_detector import detect_speaker_roles
from .character_registry import available_characters


ROLE_FALLBACKS = {
    "teacher": ["scientist_01", "businessman_01"],
    "student": ["tall_student_01", "college_student_01"],
    "college_student": ["student_01", "tall_student_01"],
    "tall_student": ["student_01", "college_student_01"],
    "doctor": ["scientist_01", "teacher_01"],
    "developer": ["scientist_01", "college_student_01"],
    "scientist": ["developer_01", "teacher_01"],
    "businessman": ["developer_01", "teacher_01"],
    "gamer": ["college_student_01", "student_01"],
    "athlete": ["tall_student_01", "traveller_01"],
    "traveller": ["athlete_01", "college_student_01"]
}


def recommend_characters(story, speakers, characters=None):

    if characters is None:
        characters = available_characters()

    character_map = {
        item["id"]: item
        for item in characters
        if item.get("available", True)
    }

    if not 1 <= len(speakers) <= 5:
        raise ValueError("Expected one to five speakers")

    if len({s["id"] for s in speakers}) != len(speakers):
        raise ValueError("Duplicate speaker IDs")

    if len(character_map) < len(speakers):
        raise ValueError("Insufficient unique characters")

    roles = detect_speaker_roles(story, speakers)

    def score(speaker, character_id):

        role = roles[speaker["id"]]

        if character_id == role["character_id"]:

            if role["source"] == "speaker_name":
                return 1000

            return 100

        fallbacks = ROLE_FALLBACKS.get(
            role["role"], []
        )

        if character_id in fallbacks:
            return 50 - fallbacks.index(character_id)

        return 0

    candidates = permutations(
        sorted(character_map),
        len(speakers)
    )

    selected = max(
        candidates,
        key=lambda ids: sum(
            score(speaker, character_id)
            for speaker, character_id
            in zip(speakers, ids)
        )
    )

    results = {}

    for speaker, character_id in zip(speakers, selected):

        speaker_id = speaker["id"]
        role = roles[speaker_id]
        character = character_map[character_id]

        results[speaker_id] = {
            "speaker": speaker_id,
            "role": role["role"],
            "role_source": role["source"],
            "character_id": character_id,
            "character_name": character["name"],
            "personality": character["personality"],
            "exact_match": (
                character_id == role["character_id"]
            ),
            "score": score(speaker, character_id)
        }

    return results
