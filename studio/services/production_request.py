import sys
from copy import deepcopy
from pathlib import Path

from services.production_submission import (
    validate_submission,
    save_submission
)

ROOT = Path(__file__).resolve().parents[2]

ENGINE = str(ROOT / "engine")

if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)

from production_config import ProductionConfig
from manual_cast_engine import resolve_manual_cast
from manual_voice_engine import resolve_manual_voices
from character_library_engine import load_library


def build_production_request(
    episode,
    story,
    casting,
    language="en",
    voice_backend="piper",
    threads=8,
    model="qwen2.5:7b",
    subtitle_style="viral"
):

    story = deepcopy(story)

    config = ProductionConfig(
        episode_id=episode,
        language=language,
        voice_backend=voice_backend,
        threads=threads,
        model=model,
        vertical=True,
        subtitle_style=subtitle_style
    )

    validate_submission(
        episode,
        story,
        language
    )

    if casting["language"] != language:
        raise ValueError("Casting language mismatch")

    if casting["voice_backend"] != voice_backend:
        raise ValueError("Casting backend mismatch")

    assignments = casting["characters"]

    if len(assignments) != 2:
        raise ValueError("Exactly two assignments required")

    if {c["speaker"] for c in assignments} != {"A", "B"}:
        raise ValueError("Invalid speaker assignments")

    story["cast"] = {
        c["speaker"]: c["character_id"]
        for c in assignments
    }

    story["voices"] = {
        c["speaker"]: c["voice_model"]
        for c in assignments
    }

    resolve_manual_cast(
        story,
        load_library()
    )

    resolve_manual_voices(
        story,
        language,
        voice_backend
    )

    return {
        "episode": episode,
        "mode": "manual",
        "language": language,
        "voice_backend": voice_backend,
        "threads": threads,
        "model": model,
        "subtitle_style": config.subtitle_style,
        "vertical": True,
        "fps": config.fps,
        "resolution": list(config.resolution),
        "story": story
    }


def build_production_command(
    request,
    destination_root=None
):

    episode = request["episode"]

    story_path = save_submission(
        episode,
        request["story"],
        destination_root=destination_root,
        language=request["language"]
    )

    return [
        sys.executable,
        "-u",
        str(ROOT / "production_main.py"),
        "--episode", episode,
        "--prompt", request["story"]["title"],
        "--story-file", str(story_path),
        "--language", request["language"],
        "--voice-backend", request["voice_backend"],
        "--threads", str(request["threads"]),
        "--model", request["model"],
        "--vertical",
        "--subtitle-style", request.get("subtitle_style", "viral")
    ]
