
import json
import re
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config" / "characters"

HAIRSTYLES = {
    "short", "side_swept", "spiky"
}

OUTFITS = {
    "hoodie", "gamer", "casual", "formal",
    "lab_coat", "sportswear", "jacket", "doctor"
}

ACCESSORIES = {
    "headphones", "round_glasses",
    "rectangular_glasses", "backpack"
}

FACIAL_HAIR = {
    "none", "moustache", "goatee",
    "short_beard", "full_beard", "stubble"
}

ANIMATION_FIELDS = {
    "facial_expressions",
    "blinking",
    "lip_sync",
    "gestures",
    "listener_reactions",
    "head_motion"
}


# ===================================
# CHARACTER VALIDATION
# ===================================

def validate_character(config):

    errors = []

    if not isinstance(config, dict):
        return ["Configuration must be a JSON object"]

    def section(name, required=False):

        if name not in config:
            if required:
                errors.append(f"Missing section: {name}")
            return {}

        value = config[name]

        if not isinstance(value, dict):
            errors.append(f"{name} must be an object")
            return {}

        return value

    def check_color(data, key, path, required=False):

        if key not in data:
            if required:
                errors.append(f"Missing field: {path}")
            return

        value = data[key]

        if not isinstance(value, str) or not re.fullmatch(
            r"#[0-9A-Fa-f]{6}", value
        ):
            errors.append(
                f"{path} must be a valid #RRGGBB color"
            )

    def check_number(value, path, minimum, maximum):

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not minimum <= value <= maximum
        ):
            errors.append(
                f"{path} must be between "
                f"{minimum} and {maximum}"
            )

    # Character identity

    character_id = config.get("id")

    if not isinstance(character_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]+", character_id
    ):
        errors.append("Invalid character ID")

    name = config.get("name")

    if not isinstance(name, str) or not name.strip():
        errors.append("Character name is required")

    # Body configuration

    body = section("body", required=True)

    for field in (
        "height_scale", "width_scale", "head_scale"
    ):
        check_number(
            body.get(field, 1.0),
            f"body.{field}",
            0.7,
            1.4
        )

    check_color(
        body, "skin_color",
        "body.skin_color", required=True
    )

    # Hair configuration

    hair = section("hair", required=True)

    style = hair.get("style")

    if not isinstance(style, str) or style not in HAIRSTYLES:
        errors.append(f"Unsupported hairstyle: {style}")

    check_color(
        hair, "color",
        "hair.color", required=True
    )

    # Clothing configuration

    clothing = section("clothing", required=True)

    outfit = clothing.get("style")

    if not isinstance(outfit, str) or outfit not in OUTFITS:
        errors.append(f"Unsupported clothing style: {outfit}")

    for field in ("primary_color", "secondary_color"):
        check_color(
            clothing, field,
            f"clothing.{field}", required=True
        )

    # Optional face configuration

    face = section("face")

    if face.get("eye_color") is not None:
        check_color(face, "eye_color", "face.eye_color")

    check_color(
        face,
        "facial_hair_color",
        "face.facial_hair_color"
    )

    facial_hair = face.get("facial_hair", "none")

    if (
        not isinstance(facial_hair, str)
        or facial_hair not in FACIAL_HAIR
    ):
        errors.append(
            f"Unsupported facial hair: {facial_hair}"
        )

    # Accessories

    accessories = config.get("accessories", [])

    if not isinstance(accessories, list):
        errors.append("Accessories must be a list")

    elif not all(isinstance(a, str) for a in accessories):
        errors.append("Accessory names must be strings")

    else:

        unsupported = set(accessories) - ACCESSORIES

        if unsupported:
            errors.append(
                f"Unsupported accessories: {unsupported}"
            )

        if len(accessories) != len(set(accessories)):
            errors.append("Duplicate accessories")

        if (
            "headphones" in accessories
            and outfit not in ("gamer", "hoodie")
        ):
            errors.append(
                "Headphones require gamer or hoodie outfit"
            )

        if (
            "round_glasses" in accessories
            and "rectangular_glasses" in accessories
        ):
            errors.append("Select only one glasses style")

    # Personality configuration

    personality = section("personality")

    personality_type = personality.get("type", "neutral")

    if (
        not isinstance(personality_type, str)
        or not personality_type.strip()
    ):
        errors.append("Invalid personality type")

    for field in (
        "gesture_intensity",
        "head_motion_intensity",
        "reaction_intensity"
    ):
        check_number(
            personality.get(field, 1.0),
            f"personality.{field}",
            0.0,
            1.0
        )

    # Animation configuration

    animation = section("animation")

    for field in ANIMATION_FIELDS:

        if field in animation:

            if not isinstance(animation[field], bool):
                errors.append(
                    f"animation.{field} must be true or false"
                )

    return errors


# ===================================
# VALIDATE COMPLETE CHARACTER LIBRARY
# ===================================

def validate_library():

    valid = 0
    invalid = 0
    seen_ids = set()

    print("=" * 60)
    print("TOONFORGE CHARACTER VALIDATOR")
    print("=" * 60)

    for path in sorted(CONFIG_DIR.glob("*.json")):

        try:

            config = json.loads(
                path.read_text(encoding="utf-8-sig")
            )

            errors = validate_character(config)

            if isinstance(config, dict):

                character_id = config.get("id")

                if isinstance(character_id, str):

                    normalized_id = character_id.casefold()

                    if normalized_id in seen_ids:
                        errors.append(
                            f"Duplicate character ID: {character_id}"
                        )

                    seen_ids.add(normalized_id)

        except (OSError, ValueError) as error:

            errors = [str(error)]

        if errors:

            invalid += 1

            print(f"\n[INVALID] {path.name}")

            for error in errors:
                print("  ERROR:", error)

        else:

            valid += 1

            print(f"[VALID] {path.name}")

    print("\n" + "=" * 60)
    print("TOTAL TEMPLATES:", valid + invalid)
    print("VALID TEMPLATES:", valid)
    print("INVALID TEMPLATES:", invalid)

    if invalid == 0 and valid > 0:
        print("TOONFORGE VALIDATION SUCCESS")
    else:
        print("TOONFORGE VALIDATION FAILED")

    print("=" * 60)

    return invalid == 0 and valid > 0


if __name__ == "__main__":

    raise SystemExit(
        0 if validate_library() else 1
    )
