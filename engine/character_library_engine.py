
import argparse
import json
from character_validator import validate_character
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CONFIG_DIR = ROOT / "config" / "characters"

ASSET_DIR = ROOT / "assets" / "characters" / "templates"

PREVIEW_DIR = ROOT / "outputs" / "character_templates"


# ===================================
# CHARACTER LIBRARY
# ===================================

def load_library():

    library = {}

    for path in sorted(CONFIG_DIR.glob("*.json")):

        try:

            config = json.loads(
                path.read_text(encoding="utf-8-sig")
            )

            errors = validate_character(config)

            if errors:
                raise ValueError("; ".join(errors))

            character_id = config["id"]

            if not isinstance(character_id, str):
                raise ValueError("Invalid character ID")

            if not character_id.replace("_", "").isalnum():
                raise ValueError("Invalid character ID")

            if character_id in library:
                raise ValueError("Duplicate character ID")

            asset = ASSET_DIR / f"{character_id}.blend"

            preview = PREVIEW_DIR / (
                f"{character_id}_preview.png"
            )

            library[character_id] = {
                "id": character_id,
                "name": config["name"],
                "template": path.stem,
                "hair": config["hair"]["style"],
                "outfit": config["clothing"]["style"],
                "accessories": config.get(
                    "accessories", []
                ),
                "personality": config.get(
                    "personality", {}
                ).get("type", "neutral"),
                "config": str(path),
                "asset": str(asset),
                "preview": str(preview),
                "asset_exists": asset.is_file(),
                "preview_exists": preview.is_file()
            }

        except (OSError, ValueError, KeyError, TypeError) as error:

            print(
                f"INVALID TEMPLATE: {path.name}"
            )

            print("ERROR:", error)

    return library


# ===================================
# DISPLAY CHARACTERS
# ===================================

def display_library(library):

    print("=" * 65)
    print("TOONFORGE CHARACTER LIBRARY")
    print("=" * 65)

    for index, character in enumerate(
        library.values(), start=1
    ):

        print(f"\n[{index}] {character['name']}")

        print("ID:", character["id"])

        print("Hair:", character["hair"])

        print("Outfit:", character["outfit"])

        print(
            "Accessories:",
            ", ".join(character["accessories"])
            or "None"
        )

        print(
            "Personality:",
            character["personality"]
        )

        print(
            "Asset:",
            "AVAILABLE"
            if character["asset_exists"]
            else "NOT GENERATED"
        )

        print(
            "Preview:",
            "AVAILABLE"
            if character["preview_exists"]
            else "NOT GENERATED"
        )

    print("\n" + "=" * 65)

    print("TOTAL CHARACTERS:", len(library))

    print(
        "AVAILABLE ASSETS:",
        sum(
            c["asset_exists"]
            for c in library.values()
        )
    )

    print(
        "AVAILABLE PREVIEWS:",
        sum(
            c["preview_exists"]
            for c in library.values()
        )
    )

    print("=" * 65)


# ===================================
# SEARCH CHARACTERS
# ===================================

def search_library(library, query):

    query = query.lower().strip()

    results = {}

    for character_id, character in library.items():

        searchable = " ".join([
            character["id"],
            character["name"],
            character["template"],
            character["hair"],
            character["outfit"],
            character["personality"],
            " ".join(character["accessories"])
        ]).lower()

        if query in searchable:

            results[character_id] = character

    return results


# ===================================
# CHARACTER DETAILS
# ===================================

def show_character(library, character_id):

    character = library.get(character_id)

    if character is None:

        print("CHARACTER NOT FOUND:", character_id)

        return

    print(
        json.dumps(character, indent=4)
    )


# ===================================
# COMMAND LINE
# ===================================

def main():

    parser = argparse.ArgumentParser(
        description="ToonForge Character Library"
    )

    parser.add_argument(
        "--list",
        action="store_true"
    )

    parser.add_argument(
        "--search",
        type=str
    )

    parser.add_argument(
        "--info",
        type=str
    )

    args = parser.parse_args()

    library = load_library()

    if args.search is not None:

        results = search_library(
            library, args.search
        )

        display_library(results)

    elif args.info:

        show_character(library, args.info)

    else:

        display_library(library)


if __name__ == "__main__":

    main()
