import argparse
import json
from pathlib import Path

from production_config import ProductionConfig, ROOT
from production_story_engine import validate_story
from character_selection_engine import select_characters
from character_library_engine import load_library
from manual_cast_engine import resolve_manual_cast
from character_cache_engine import check_cache
from character_cache_recovery_engine import ensure_character_ready


VOICE_MODELS = {
    "A": "en_US-ryan-medium",
    "B": "en_US-lessac-medium"
}


def generate_production_cast(config, prompt):

    config.prepare()

    if not config.story.is_file():
        raise FileNotFoundError(config.story)

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    validate_story(story, config.language)

    speakers = sorted({
        line["speaker"]
        for line in story["dialogue"]
    })

    if speakers != ["A", "B"]:
        raise RuntimeError("Expected exactly two speakers")

    print("=" * 60)
    print("TOONFORGE PRODUCTION CAST")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])
    print("PROMPT:", prompt)

    library = load_library()

    selected = resolve_manual_cast(story, library)

    if selected is None:

        selected = select_characters(
            prompt,
            limit=len(speakers)
        )

        print("CAST MODE: AUTOMATIC")

    else:

        print("CAST MODE: MANUAL")

    if len(selected) != len(speakers):
        raise RuntimeError(
            "Unable to identify exactly two characters"
        )

    audio_manifest_path = config.audio / "audio_manifest.json"

    if not audio_manifest_path.is_file():
        raise FileNotFoundError(audio_manifest_path)

    audio_manifest = json.loads(
        audio_manifest_path.read_text(encoding="utf-8-sig")
    )

    backend = audio_manifest.get("voice_backend", "piper")

    selected_voices = audio_manifest.get("selected_voices")

    if selected_voices is None:

        if backend == "indic-parler":
            selected_voices = {"A": "Aman", "B": "Rani"}

        elif config.language == "hi":
            selected_voices = {
                "A": "hi_IN-pratham-medium",
                "B": "hi_IN-priyamvada-medium"
            }

        else:
            selected_voices = VOICE_MODELS

    if set(selected_voices) != {"A", "B"}:
        raise RuntimeError("Invalid audio voice mapping")

    if story.get("voices") is not None:

        if backend != config.voice_backend:
            raise RuntimeError("Custom voice backend mismatch")

        if selected_voices != story["voices"]:
            raise RuntimeError("Custom voice mapping mismatch")

    characters = []

    for speaker, character in zip(speakers, selected):

        character_id = character["id"]

        if character_id not in library:
            raise RuntimeError(
                f"Unknown character: {character_id}"
            )

        recovery = ensure_character_ready(character_id)

        entry = load_library()[character_id]

        asset = Path(entry["asset"])

        if not asset.is_file():
            raise FileNotFoundError(asset)

        if asset.stat().st_size <= 0:
            raise RuntimeError(
                f"Empty character asset: {character_id}"
            )

        cache_status = check_cache(entry)

        if cache_status not in ("VALID", "UNTRACKED"):
            raise RuntimeError(
                f"Character cache requires attention: "
                f"{character_id} - {cache_status}"
            )

        voice = selected_voices[speaker]

        if backend == "piper":

            voice_path = ROOT / "assets" / "voices" / (
                voice + ".onnx"
            )

            voice_config = voice_path.with_suffix(".onnx.json")

            if not voice_path.is_file():
                raise FileNotFoundError(voice_path)

            if not voice_config.is_file():
                raise FileNotFoundError(voice_config)

        characters.append({
            "speaker": speaker,
            "actor_id": speaker,
            "id": character_id,
            "character_id": character_id,
            "name": entry["name"],
            "matched_role": character["matched_role"],
            "personality": entry["personality"],
            "voice_model": voice,
            "voice_backend": backend,
            "asset": asset.relative_to(ROOT).as_posix(),
            "asset_exists": True,
            "asset_size_mb": round(
                asset.stat().st_size / (1024 * 1024),
                2
            ),
            "cache_status": cache_status,
            "cache_recovery": recovery
        })

        print("\nSPEAKER:", speaker)
        print("CHARACTER:", character_id)
        print("PERSONALITY:", entry["personality"])
        print("VOICE:", voice)
        print("CACHE:", cache_status)
        print("ASSET EXISTS: PASSED")

    ids = {
        character["character_id"]
        for character in characters
    }

    if len(ids) != len(characters):
        raise RuntimeError("Duplicate character selection")

    manifest = {
        "project": "ToonForge-AI",
        "version": "1.0",
        "episode": config.episode_id,
        "title": story["title"],
        "language": config.language,
        "environment": story["environment"],
        "prompt": prompt,
        "total_characters": len(characters),
        "cache_recovery_summary": {
            "reused": sum(
                c["cache_recovery"]["action"] == "REUSED"
                for c in characters
            ),
            "recovered": sum(
                c["cache_recovery"]["action"] == "RECOVERED"
                for c in characters
            )
        },
        "characters": characters
    }

    temporary = config.cast.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            manifest,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(config.cast)

    print("\n" + "=" * 60)
    print("PRODUCTION CAST SUMMARY")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("CHARACTERS:", len(characters))
    print("UNIQUE CHARACTERS:", len(ids))
    print("SPEAKERS:", len(speakers))
    print("OUTPUT:", config.cast)
    print("CAST VALIDATION: PASSED")
    print("TOONFORGE PRODUCTION CAST SUCCESS")

    return manifest


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--prompt",
        required=True
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--voice-backend",
        choices=["piper", "indic-parler", "kokoro"],
        default="piper"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        voice_backend=args.voice_backend
    )

    generate_production_cast(
        config,
        args.prompt
    )


if __name__ == "__main__":
    main()