
import argparse
import json
import re
from pathlib import Path

from character_library_engine import load_library
from character_cache_engine import check_cache

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs" / "character_selection"

# ===================================
# CHARACTER ROLE ALIASES
# ===================================

ROLE_ALIASES = {

    "gamer_01": [
        "gamer", "gaming streamer",
        "video game player", "streamer"
    ],

    "doctor_01": [
        "doctor", "physician",
        "surgeon", "medical professional"
    ],

    "scientist_01": [
        "scientist", "researcher",
        "chemist", "physicist"
    ],

    "developer_01": [
        "developer", "programmer",
        "software engineer", "coder"
    ],

    "teacher_01": [
        "teacher", "professor",
        "educator", "lecturer"
    ],

    "businessman_01": [
        "businessman", "entrepreneur",
        "business owner", "ceo"
    ],

    "athlete_01": [
        "athlete", "footballer",
        "sports player", "runner"
    ],

    "traveller_01": [
        "traveller", "traveler",
        "tourist", "explorer"
    ],

    "student_01": [
        "student", "school student",
        "schoolboy"
    ],

    "college_student_01": [
        "college student",
        "university student",
        "undergraduate"
    ],

    "tall_student_01": [
        "tall student",
        "tall schoolboy"
    ]
}


# ===================================
# NORMALIZE TEXT
# ===================================

def normalize(text):

    text = text.lower()

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text
    )

    return text.strip()


# ===================================
# AUTOMATIC CHARACTER SELECTION
# ===================================

def select_characters(prompt, limit=4):

    if not prompt.strip():
        raise ValueError("Prompt cannot be empty")

    if limit < 1:
        raise ValueError("Limit must be positive")

    library = load_library()

    normalized_prompt = normalize(prompt)

    matches = []

    for character_id, character in library.items():

        aliases = set(
            ROLE_ALIASES.get(character_id, [])
        )

        aliases.add(character["name"])
        aliases.add(character["template"])
        aliases.add(character_id)

        for alias in aliases:

            phrase = normalize(alias)

            pattern = (
                r"\b" + re.escape(phrase) + r"\b"
            )

            for match in re.finditer(
                pattern,
                normalized_prompt
            ):

                matches.append({
                    "id": character_id,
                    "role": phrase,
                    "start": match.start(),
                    "end": match.end(),
                    "length": len(phrase)
                })

    # Prefer specific roles over generic roles

    matches.sort(
        key=lambda item: (
            -item["length"],
            item["start"],
            item["id"]
        )
    )

    accepted = []

    for match in matches:

        overlaps = any(
            match["start"] < item["end"]
            and match["end"] > item["start"]
            for item in accepted
        )

        if not overlaps:
            accepted.append(match)

    # Preserve order of appearance

    accepted.sort(
        key=lambda item: item["start"]
    )

    selected = []

    seen = set()

    for match in accepted:

        character_id = match["id"]

        if character_id in seen:
            continue

        character = library[character_id]

        selected.append({

            "speaker": chr(65 + len(selected)),

            "id": character_id,

            "name": character["name"],

            "matched_role": match["role"],

            "personality": character["personality"],

            "cache_status": check_cache(character),

            "asset": Path(
                character["asset"]
            ).relative_to(ROOT).as_posix(),

            "preview": Path(
                character["preview"]
            ).relative_to(ROOT).as_posix()

        })

        seen.add(character_id)

        if len(selected) >= limit:
            break

    return selected


# ===================================
# SAVE SELECTION
# ===================================

def save_selection(prompt, characters):

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = OUTPUT / "selected_characters.json"

    result = {
        "prompt": prompt,
        "total_characters": len(characters),
        "characters": characters
    }

    destination.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    return destination


# ===================================
# COMMAND LINE INTERFACE
# ===================================

def main():

    parser = argparse.ArgumentParser(
        description="ToonForge Character Selection"
    )

    parser.add_argument(
        "--prompt",
        required=True
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=4
    )

    args = parser.parse_args()

    if not 1 <= args.limit <= 26:
        parser.error("Limit must be between 1 and 26")

    print("=" * 60)
    print("TOONFORGE CHARACTER SELECTION")
    print("=" * 60)

    print("PROMPT:", args.prompt)

    characters = select_characters(
        args.prompt,
        args.limit
    )

    if not characters:

        print("NO MATCHING CHARACTERS FOUND")

        raise SystemExit(1)

    for character in characters:

        print("\nSPEAKER:", character["speaker"])
        print("CHARACTER:", character["name"])
        print("ID:", character["id"])
        print("MATCHED ROLE:", character["matched_role"])
        print("PERSONALITY:", character["personality"])
        print("CACHE:", character["cache_status"])

    destination = save_selection(
        args.prompt,
        characters
    )

    print("\n" + "=" * 60)

    print("SELECTED CHARACTERS:", len(characters))

    print("SELECTION SAVED:", destination)

    print("TOONFORGE CHARACTER SELECTION SUCCESS")

    print("=" * 60)


if __name__ == "__main__":

    main()

