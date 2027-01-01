import json
import string
from pathlib import Path


EMOTIONS = [
    "neutral",
    "happy",
    "sad",
    "angry",
    "surprised",
    "confused"
]

ACTIONS = [
    "talk",
    "gesture",
    "nod"
]

CAMERAS = [
    "auto",
    "wide",
    "medium",
    "close_up",
    "reaction",
    "ots",
    "side",
    "rear"
]


def parse_dialogue(raw_story):

    speakers = {}
    dialogues = []

    for line_number, line in enumerate(
        raw_story.splitlines(), start=1
    ):

        line = line.strip()

        if not line:
            continue

        if ":" not in line:
            raise ValueError(
                f"Line {line_number}: Use Speaker: Dialogue format"
            )

        name, text = line.split(":", 1)

        name = name.strip()
        text = text.strip()

        if not name or not text:
            raise ValueError(
                f"Line {line_number}: Speaker or dialogue missing"
            )

        if len(text.split()) > 30:
            raise ValueError(
                f"Line {line_number}: Dialogue exceeds 30 words"
            )

        key = name.casefold()

        if key not in speakers:

            if len(speakers) >= 26:
                raise ValueError("Too many speakers")

            speakers[key] = {
                "id": string.ascii_uppercase[len(speakers)],
                "name": name
            }

        dialogues.append({
            "speaker": speakers[key]["id"],
            "text": text,
            "emotion": "neutral",
            "action": "talk",
            "camera": "close_up"
        })

    if not dialogues:
        raise ValueError("Story contains no dialogue")

    return dialogues, list(speakers.values())


def build_story(title, environment, raw_story):

    if not title.strip():
        raise ValueError("Story title is required")

    if not environment.strip():
        raise ValueError("Environment is required")

    dialogues, speakers = parse_dialogue(raw_story)

    story = {
        "title": title.strip(),
        "environment": environment.strip(),
        "dialogue": dialogues
    }

    return story, speakers


def save_story(story, destination):

    destination = Path(destination)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    destination.write_text(
        json.dumps(
            story,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    return destination
