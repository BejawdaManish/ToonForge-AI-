from copy import deepcopy

from multiscene_story_structure import (
    validate_multiscene_story,
)

from production_config import (
    SUPPORTED_VOICE_BACKENDS,
)


def build_multiscene_casting(story, casting):

    validate_multiscene_story(story)

    if casting.get("language") != story["language"]:
        raise ValueError("Casting language mismatch")

    backend = casting.get("voice_backend")

    if backend not in SUPPORTED_VOICE_BACKENDS:
        raise ValueError("Unsupported voice backend")

    assignments = casting.get("characters")

    if not isinstance(assignments, list):
        raise ValueError("Invalid casting assignments")

    expected_ids = {
        character["id"]
        for character in story["characters"]
    }

    registry = {}

    for assignment in assignments:

        speaker = assignment.get("speaker")

        if speaker not in expected_ids:
            raise ValueError("Unknown casting speaker")

        if speaker in registry:
            raise ValueError("Duplicate casting speaker")

        for field in (
            "character_id",
            "voice_model",
            "personality",
        ):

            value = assignment.get(field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Missing casting field: {field}"
                )

        if assignment.get("voice_backend") != backend:
            raise ValueError("Voice backend mismatch")

        registry[speaker] = deepcopy(assignment)

    if set(registry) != expected_ids:
        raise ValueError("Incomplete character casting")

    character_ids = [
        entry["character_id"]
        for entry in registry.values()
    ]

    voices = [
        entry["voice_model"]
        for entry in registry.values()
    ]

    if len(set(character_ids)) != len(character_ids):
        raise ValueError("Duplicate character models")

    if len(set(voices)) != len(voices):
        raise ValueError("Duplicate voice models")

    scene_casting = []

    for scene in story["scenes"]:

        actors = [
            deepcopy(registry[speaker])
            for speaker in scene["characters"]
        ]

        scene_casting.append({
            "scene_id": scene["id"],
            "environment": scene["environment"],
            "language": story["language"],
            "voice_backend": backend,
            "characters": actors,
        })

    return {
        "status": "PASSED",
        "language": story["language"],
        "voice_backend": backend,
        "registry": registry,
        "scenes": scene_casting,
    }
