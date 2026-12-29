import json

from copy import deepcopy
from pathlib import Path

from multiscene_story_structure import (
    validate_multiscene_story,
    upgrade_legacy_story,
)


def build_manual_multiscene_story(
    title,
    characters,
    scenes,
    language="en",
):

    story = {
        "version": "2.0",
        "title": title.strip(),
        "language": language,
        "characters": deepcopy(characters),
        "scenes": deepcopy(scenes),
    }

    for index, scene in enumerate(
        story["scenes"],
        start=1,
    ):

        scene.setdefault(
            "id",
            f"scene_{index:03d}",
        )

        scene.setdefault("dialogue", [])

        for line in scene["dialogue"]:

            line.setdefault("emotion", "neutral")
            line.setdefault("action", "talk")
            line.setdefault("camera", "close_up")

    report = validate_multiscene_story(story)

    report["mode"] = "MANUAL"
    report["source"] = "User-supplied script"

    return story, report


def load_manual_multiscene_story(
    path,
    language="en",
):

    source = Path(path).resolve()

    if not source.is_file():
        raise FileNotFoundError(
            f"Story file not found: {source}"
        )

    story = json.loads(
        source.read_text(encoding="utf-8-sig")
    )

    if story.get("version") != "2.0":

        if "version" in story:
            raise ValueError(
                "Unsupported story version"
            )

        story = upgrade_legacy_story(
            story,
            language=language,
        )

    if story["language"] != language:
        raise ValueError(
            "Story language does not match requested language"
        )

    report = validate_multiscene_story(story)

    report["mode"] = "MANUAL"
    report["source"] = str(source)

    return story, report


def save_manual_multiscene_story(
    story,
    destination,
):

    validate_multiscene_story(story)

    destination = Path(destination)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = destination.with_suffix(
        destination.suffix + ".tmp"
    )

    temporary.write_text(
        json.dumps(
            story,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    temporary.replace(destination)

    return destination
