import json
import re
from pathlib import Path

from services.environment_registry import get_environment

ROOT = Path(__file__).resolve().parents[2]

SUBMISSIONS = ROOT / "outputs" / "studio_submissions"


def validate_submission(
    episode,
    story,
    language="en",
    hindi_hinglish=None
):

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", episode):
        raise ValueError("Invalid episode ID")

    if not story.get("title", "").strip():
        raise ValueError("Story title is required")

    get_environment(story.get("environment"))

    dialogue = story.get("dialogue", [])

    if not dialogue:
        raise ValueError("Dialogue is required")

    speakers = {
        line["speaker"] for line in dialogue
    }

    if speakers != {"A", "B"}:
        raise ValueError("Exactly two speakers are required")

    for index, line in enumerate(dialogue, 1):

        text = line.get("text", "").strip()

        if not text:
            raise ValueError(f"Line {index}: Empty dialogue")

        if len(text.split()) > 30:
            raise ValueError(f"Line {index}: Exceeds 30 words")

    if language not in ("en", "hi"):
        raise ValueError("Unsupported language")

    import sys

    engine_path = str(ROOT / "engine")

    if engine_path not in sys.path:
        sys.path.insert(0, engine_path)

    from manual_story_engine import validate_manual_story

    validate_manual_story(
        story,
        language,
        hindi_hinglish=hindi_hinglish
    )

    return True


def save_submission(
    episode,
    story,
    destination_root=None,
    language="en",
    hindi_hinglish=None
):

    validate_submission(
        episode,
        story,
        language,
        hindi_hinglish=hindi_hinglish
    )

    base = (
        Path(destination_root)
        if destination_root is not None
        else SUBMISSIONS
    )

    folder = base / episode

    folder.mkdir(parents=True, exist_ok=True)

    destination = folder / "story.json"

    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            story,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(destination)

    return destination
