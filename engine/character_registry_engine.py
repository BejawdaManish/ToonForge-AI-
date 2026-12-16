
import json
from pathlib import Path
from datetime import datetime, timezone

from character_library_engine import load_library
from character_validator import validate_library

ROOT = Path(__file__).resolve().parents[1]

REGISTRY_DIR = ROOT / "config" / "registry"

REGISTRY_FILE = REGISTRY_DIR / "characters.json"


# ===================================
# BUILD CHARACTER REGISTRY
# ===================================

def build_registry():

    if not validate_library():
        raise ValueError("Character validation failed")

    library = load_library()

    characters = []

    for character in library.values():

        config_path = Path(character["config"])

        config = json.loads(
            config_path.read_text(encoding="utf-8-sig")
        )

        entry = {
            "id": character["id"],
            "name": character["name"],
            "template": character["template"],
            "body": config["body"],
            "hair": config["hair"],
            "face": config.get("face", {}),
            "clothing": config["clothing"],
            "accessories": config.get("accessories", []),
            "personality": config.get("personality", {}),
            "animation": config.get("animation", {}),
            "paths": {
                "config": config_path.relative_to(
                    ROOT
                ).as_posix(),

                "asset": Path(
                    character["asset"]
                ).relative_to(ROOT).as_posix(),

                "preview": Path(
                    character["preview"]
                ).relative_to(ROOT).as_posix()
            },
            "availability": {
                "asset": character["asset_exists"],
                "preview": character["preview_exists"]
            }
        }

        characters.append(entry)

        print("REGISTERED:", character["id"])

    registry = {
        "project": "ToonForge AI",
        "registry_version": "1.0",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_characters": len(characters),
        "available_assets": sum(
            c["availability"]["asset"]
            for c in characters
        ),
        "available_previews": sum(
            c["availability"]["preview"]
            for c in characters
        ),
        "characters": characters
    }

    REGISTRY_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_file = REGISTRY_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        json.dumps(registry, indent=4),
        encoding="utf-8"
    )

    temporary_file.replace(REGISTRY_FILE)

    print("\n" + "=" * 60)
    print("TOONFORGE REGISTRY SUCCESS")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(characters))

    print(
        "AVAILABLE ASSETS:",
        registry["available_assets"]
    )

    print(
        "AVAILABLE PREVIEWS:",
        registry["available_previews"]
    )

    print("REGISTRY SAVED:", REGISTRY_FILE)

    return registry


if __name__ == "__main__":

    build_registry()
