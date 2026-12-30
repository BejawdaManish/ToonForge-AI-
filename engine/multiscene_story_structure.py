from copy import deepcopy

CHARACTER_IDS = ("A", "B", "C", "D", "E")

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

    if not isinstance(characters, list) or not 1 <= len(characters) <= 5:
        raise ValueError("Expected one to five story characters")

    character_ids = set()

    for character in characters:

        if not isinstance(character, dict):
            raise ValueError("Invalid character")

        character_id = character.get("id")

        if character_id not in CHARACTER_IDS:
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
            {"id": actor, "role": f"Speaker {actor}"}
            for actor in story.get("scene_characters", [])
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


SCENE_TRANSITIONS = (
    "cut",
    "dissolve",
    "fade",
    "wipe",
)


def plan_scene_transitions(story):

    validate_multiscene_story(story)

    scenes = story["scenes"]
    transitions = []

    for index in range(1, len(scenes)):

        previous = scenes[index - 1]
        current = scenes[index]

        transition = current.get(
            "transition", "cut"
        )

        if transition not in SCENE_TRANSITIONS:
            raise ValueError(
                f"Unsupported transition: {transition}"
            )

        duration_frames = current.get(
            "transition_frames",
            0 if transition == "cut" else 6
        )

        if type(duration_frames) is not int:
            raise ValueError(
                "Transition duration must be an integer"
            )

        if transition == "cut":

            if duration_frames != 0:
                raise ValueError(
                    "Cut must have zero transition frames"
                )

        elif not 3 <= duration_frames <= 15:

            raise ValueError(
                "Transition requires 3 to 15 frames"
            )

        transitions.append({
            "from_scene": previous["id"],
            "to_scene": current["id"],
            "from_environment": previous["environment"],
            "to_environment": current["environment"],
            "transition": transition,
            "duration_frames": duration_frames,
            "preserve_audio": True,
            "preserve_subtitle_timing": True
        })

    return transitions


def build_scene_transition_filters(story, scene_frames, fps=30):

    transitions = plan_scene_transitions(story)

    if len(scene_frames) != len(story["scenes"]):
        raise ValueError("Scene frame count mismatch")

    if fps <= 0:
        raise ValueError("Invalid FPS")

    filters = []
    labels = []

    transition_modes = {
        "dissolve": "fade",
        "fade": "fadeblack",
        "wipe": "wipeleft"
    }

    for index, frames in enumerate(scene_frames):

        if type(frames) is not int or frames <= 0:
            raise ValueError("Invalid scene frame count")

        filters.append(
            f"[{index}:v]fps={fps},"
            f"settb=1/{fps},"
            f"setpts=PTS-STARTPTS,"
            f"format=yuv420p[src{index}]"
        )

        outgoing = (
            index < len(transitions)
            and transitions[index]["transition"] != "cut"
        )

        if outgoing:

            filters.append(
                f"[src{index}]split=2"
                f"[main{index}][tail{index}]"
            )

        else:

            filters.append(
                f"[src{index}]null[main{index}]"
            )

        if index == 0:

            labels.append("[main0]")
            continue

        transition = transitions[index - 1]
        mode = transition["transition"]
        duration = transition["duration_frames"]

        if mode == "cut":

            labels.append(f"[main{index}]")
            continue

        if duration >= frames:
            raise ValueError(
                "Transition exceeds scene duration"
            )

        previous = index - 1
        previous_frames = scene_frames[previous]

        filters.append(
            f"[tail{previous}]"
            f"trim=start_frame={previous_frames - 1},"
            f"setpts=PTS-STARTPTS,"
            f"tpad=stop_mode=clone:stop={duration}"
            f"[hold{index}]"
        )

        filters.append(
            f"[hold{index}][main{index}]"
            f"xfade=transition={transition_modes[mode]}:"
            f"duration={duration / fps:.9f}:offset=0,"
            f"trim=end_frame={frames},"
            f"setpts=PTS-STARTPTS"
            f"[scene{index}]"
        )

        labels.append(f"[scene{index}]")

    filters.append(
        "".join(labels)
        + f"concat=n={len(labels)}:v=1:a=0[combined]"
    )

    return ";".join(filters)
