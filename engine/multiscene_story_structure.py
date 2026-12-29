from copy import deepcopy

from production_config import ENVIRONMENTS
from production_story_engine import (
    EMOTIONS,
    ACTIONS,
    CAMERAS,
    validate_story,
)


def validate_multiscene_story(story):

    if not isinstance(story, dict):
        raise ValueError("Story must be an object")

    if story.get("version") != "2.0":
        raise ValueError("Expected story version 2.0")

    title = story.get("title")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Story title is required")

    if story.get("language") not in ("en", "hi"):
        raise ValueError("Unsupported story language")

    characters = story.get("characters")

    if not isinstance(characters, list) or len(characters) != 2:
        raise ValueError("Expected two story characters")

    character_ids = set()

    for character in characters:

        if not isinstance(character, dict):
            raise ValueError("Invalid character")

        character_id = character.get("id")

        if character_id not in ("A", "B"):
            raise ValueError("Invalid character ID")

        if character_id in character_ids:
            raise ValueError("Duplicate character ID")

        role = character.get("role")

        if not isinstance(role, str) or not role.strip():
            raise ValueError("Character role is required")

        character_ids.add(character_id)

    scenes = story.get("scenes")

    if not isinstance(scenes, list) or not scenes:
        raise ValueError("At least one scene is required")

    scene_ids = set()
    total_dialogues = 0
    total_words = 0

    for scene in scenes:

        if not isinstance(scene, dict):
            raise ValueError("Invalid scene")

        scene_id = scene.get("id")

        if not isinstance(scene_id, str) or not scene_id.strip():
            raise ValueError("Scene ID is required")

        if scene_id in scene_ids:
            raise ValueError("Duplicate scene ID")

        scene_ids.add(scene_id)

        if scene.get("environment") not in ENVIRONMENTS:
            raise ValueError("Unsupported scene environment")

        description = scene.get("description")

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Scene description is required")

        actors = scene.get("characters")

        if not isinstance(actors, list) or not actors:
            raise ValueError("Scene characters are required")

        if any(actor not in character_ids for actor in actors):
            raise ValueError("Unknown scene character")

        if len(actors) != len(set(actors)):
            raise ValueError("Duplicate scene character")

        dialogue = scene.get("dialogue")

        if not isinstance(dialogue, list):
            raise ValueError("Invalid scene dialogue")

        for line in dialogue:

            if not isinstance(line, dict):
                raise ValueError("Invalid dialogue line")

            if line.get("speaker") not in actors:
                raise ValueError("Speaker is not present in scene")

            text = line.get("text")

            if not isinstance(text, str) or not text.strip():
                raise ValueError("Empty dialogue")

            if len(text.split()) > 14:
                raise ValueError("Dialogue exceeds 14 words")

            if line.get("emotion") not in EMOTIONS:
                raise ValueError("Invalid emotion")

            if line.get("action") not in ACTIONS:
                raise ValueError("Invalid action")

            if line.get("camera") not in CAMERAS:
                raise ValueError("Invalid camera")

            total_dialogues += 1
            total_words += len(text.split())

    return {
        "status": "PASSED",
        "title": title,
        "scenes": len(scenes),
        "characters": len(characters),
        "dialogues": total_dialogues,
        "words": total_words,
        "environments": list(dict.fromkeys(
            scene["environment"] for scene in scenes
        )),
    }


def upgrade_legacy_story(story, language="en"):

    validate_story(story, language)

    upgraded = {
        "version": "2.0",
        "title": story["title"],
        "language": language,
        "characters": [
            {"id": "A", "role": "Speaker A"},
            {"id": "B", "role": "Speaker B"},
        ],
        "scenes": [
            {
                "id": "scene_001",
                "environment": story["environment"],
                "description": story["title"],
                "characters": ["A", "B"],
                "dialogue": deepcopy(story["dialogue"]),
            }
        ],
    }

    validate_multiscene_story(upgraded)

    return upgraded


def validate_production_scene(story, language):

    if story.get("scene_mode") is not True:
        raise ValueError("Explicit scene mode required")

    if story.get("language") != language:
        raise ValueError("Scene language mismatch")

    validate_multiscene_story({
        "version": "2.0",
        "title": story.get("title"),
        "language": language,
        "characters": [
            {"id": "A", "role": "Speaker A"},
            {"id": "B", "role": "Speaker B"},
        ],
        "scenes": [{
            "id": story.get("scene_id"),
            "environment": story.get("environment"),
            "description": story.get("description"),
            "characters": story.get("scene_characters"),
            "dialogue": story.get("dialogue"),
        }],
    })

    if not story["dialogue"]:

        frames = story.get("silent_frames")

        if type(frames) is not int or frames <= 0:
            raise ValueError(
                "Silent scene requires positive frame count"
            )

    elif "silent_frames" in story:
        raise ValueError(
            "Speaking scene cannot specify silent frames"
        )

    return True


def validate_production_story(story, language):

    if story.get("scene_mode") is True:
        return validate_production_scene(story, language)

    return validate_story(story, language)


def plan_scene_locomotion(story, manifest):

    import re

    if story.get("scene_mode") is not True:
        return []

    validate_production_scene(story, story["language"])

    description = story["description"].casefold()
    actors = story["scene_characters"]
    total = int(manifest["total_frames"])

    if total < 60:
        return []

    if story["environment"] not in ("street", "park"):
        return []

    if len(actors) != 1 or story["dialogue"]:
        return []

    hurried = bool(re.search(
        r"\b(rush(?:es|ing)?|hurr(?:y|ies|ying)|late)\b",
        description
    ))

    walking = bool(re.search(
        r"\bwalk(?:s|ing)?\b",
        description
    ))

    if not hurried and not walking:
        return []

    return [{
        "actor_id": actors[0],
        "mode": "walk",
        "start_frame": 1,
        "end_frame": total,
        "speed_factor": 1.25 if hurried else 1.0,
        "personality_movement": True,
        "emotion_movement": False
    }]
