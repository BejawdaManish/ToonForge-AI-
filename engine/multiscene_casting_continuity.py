from copy import deepcopy
from pathlib import Path

from character_library_engine import load_library
from character_cache_engine import check_cache
from production_config import ROOT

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
    library = load_library()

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

        character_id = assignment["character_id"]

        if character_id not in library:
            raise ValueError(
                f"Unknown character: {character_id}"
            )

        entry = library[character_id]

        asset = Path(entry["asset"]).resolve()

        if not asset.is_file():
            raise FileNotFoundError(asset)

        if asset.stat().st_size <= 0:
            raise ValueError(
                f"Empty character asset: {character_id}"
            )

        if entry["personality"] != assignment["personality"]:
            raise ValueError(
                f"Character personality mismatch: {speaker}"
            )

        cache_status = check_cache(entry)

        if cache_status not in ("VALID", "UNTRACKED"):
            raise RuntimeError(
                f"Character cache requires attention: "
                f"{character_id} - {cache_status}"
            )

        resolved = deepcopy(assignment)

        resolved.update({
            "actor_id": speaker,
            "id": character_id,
            "name": entry["name"],
            "matched_role": assignment.get(
                "matched_role", "manual"
            ),
            "asset": asset.relative_to(
                ROOT.resolve()
            ).as_posix(),
            "asset_exists": True,
            "asset_size_mb": round(
                asset.stat().st_size / (1024 * 1024),
                2
            ),
            "cache_status": cache_status
        })

        registry[speaker] = resolved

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


def prepare_multiscene_production(story, casting, silent_frames=90):

    from multiscene_story_structure import validate_production_story
    from character_voice_personality_engine import (
        CharacterVoicePersonalityEngine,
    )

    if type(silent_frames) is not int or silent_frames <= 0:
        raise ValueError("Invalid silent scene duration")

    continuity = build_multiscene_casting(story, casting)

    registry = continuity["registry"]

    cast = {
        speaker: entry["character_id"]
        for speaker, entry in registry.items()
    }

    voices = {
        speaker: entry["voice_model"]
        for speaker, entry in registry.items()
    }

    personalities = CharacterVoicePersonalityEngine.resolve_cast(cast)

    for speaker, entry in registry.items():

        if personalities[speaker] != entry["personality"]:
            raise ValueError(
                f"Character personality mismatch: {speaker}"
            )

    prepared_scenes = []

    for scene, scene_casting in zip(
        story["scenes"],
        continuity["scenes"]
    ):

        production_story = {
            "scene_mode": True,
            "scene_id": scene["id"],
            "title": story["title"],
            "language": story["language"],
            "environment": scene["environment"],
            "description": scene["description"],
            "scene_characters": deepcopy(scene["characters"]),
            "dialogue": deepcopy(scene["dialogue"]),
            "cast": deepcopy(cast),
            "voices": deepcopy(voices),
        }

        if not production_story["dialogue"]:

            production_story["silent_frames"] = scene.get(
                "silent_frames",
                silent_frames
            )

        validate_production_story(
            production_story,
            story["language"]
        )

        prepared_scenes.append({
            "scene_id": scene["id"],
            "story": production_story,
            "casting": deepcopy(scene_casting),
        })

    return {
        "status": "PASSED",
        "title": story["title"],
        "language": story["language"],
        "voice_backend": continuity["voice_backend"],
        "registry": deepcopy(registry),
        "personalities": personalities,
        "scenes": prepared_scenes,
    }


def prepare_multiscene_episodes(
    story,
    casting,
    episode_prefix,
    silent_frames=90
):

    import json

    from production_config import ProductionConfig

    prepared = prepare_multiscene_production(
        story,
        casting,
        silent_frames=silent_frames
    )

    episodes = []
    pending = []

    for index, scene in enumerate(
        prepared["scenes"], start=1
    ):

        episode_id = f"{episode_prefix}_{index:03d}"

        config = ProductionConfig(
            episode_id=episode_id,
            language=prepared["language"],
            voice_backend=prepared["voice_backend"]
        )

        if config.root.exists():
            raise FileExistsError(
                f"Episode already exists: {config.root}"
            )

        characters = deepcopy(
            scene["casting"]["characters"]
        )

        for character in characters:
            character["actor_id"] = character["speaker"]

        manifest = {
            "project": "ToonForge-AI",
            "version": "2.0",
            "episode": episode_id,
            "episode_id": episode_id,
            "scene_id": scene["scene_id"],
            "title": story["title"],
            "language": prepared["language"],
            "environment": scene["story"]["environment"],
            "voice_backend": prepared["voice_backend"],
            "prompt": scene["story"]["description"],
            "total_characters": len(characters),
            "characters": characters
        }

        pending.append(
            (config, scene, manifest)
        )

    for config, scene, manifest in pending:

        config.prepare()

        for destination, data in (
            (config.story, scene["story"]),
            (config.cast, manifest)
        ):

            temporary = destination.with_suffix(".tmp")

            temporary.write_text(
                json.dumps(
                    data,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            temporary.replace(destination)

        episodes.append({
            "episode": config.episode_id,
            "scene_id": scene["scene_id"],
            "environment": scene["story"]["environment"],
            "characters": manifest["total_characters"],
            "dialogues": len(scene["story"]["dialogue"]),
            "story": str(config.story),
            "casting": str(config.cast)
        })

        print(
            "PREPARED:", config.episode_id,
            "|", scene["story"]["environment"],
            "| CHARACTERS:", manifest["total_characters"]
        )

    return {
        "status": "PREPARED",
        "title": story["title"],
        "language": prepared["language"],
        "voice_backend": prepared["voice_backend"],
        "episodes": episodes,
        "total_scenes": len(episodes)
    }
