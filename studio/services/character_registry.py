import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REGISTRY = ROOT / "config" / "registry" / "characters.json"


def load_characters():

    data = json.loads(
        REGISTRY.read_text(encoding="utf-8-sig")
    )

    characters = []

    for entry in data["characters"]:

        asset = ROOT / entry["paths"]["asset"]
        preview = ROOT / entry["paths"]["preview"]

        characters.append({
            "id": entry["id"],
            "name": entry["name"],
            "template": entry["template"],
            "personality": entry["personality"]["type"],
            "asset": str(asset),
            "preview": str(preview),
            "available": asset.is_file(),
            "preview_available": preview.is_file()
        })

    return characters


def available_characters():

    return [
        character
        for character in load_characters()
        if character["available"]
    ]


def suggest_character(speaker_name, characters):

    name = speaker_name.strip().casefold()

    for character in characters:

        if name == character["name"].casefold():
            return character["id"]

    for character in sorted(
        characters,
        key=lambda item: len(item["name"]),
        reverse=True
    ):

        if character["name"].casefold() in name:
            return character["id"]

    if characters:
        return characters[0]["id"]

    return None
