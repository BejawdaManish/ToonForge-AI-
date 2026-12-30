
import sys
import re
import json

from pathlib import Path
from copy import deepcopy

from services.runtime_validator import validate_runtime

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from multiscene_story_structure import validate_multiscene_story

from multiscene_casting_continuity import (
    prepare_multiscene_production
)


def build_multiscene_request(
    episode,
    story,
    casting,
    threads=8
):

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", episode):
        raise ValueError("Invalid multi-scene episode ID")

    if type(threads) is not int or not 1 <= threads <= 64:
        raise ValueError("Invalid thread count")

    story = deepcopy(story)
    casting = deepcopy(casting)

    report = validate_multiscene_story(story)

    prepared = prepare_multiscene_production(
        story,
        casting
    )

    for index in range(1, len(story["scenes"]) + 1):

        scene_episode = (
            ROOT / "outputs" / "episodes"
            / f"{episode}_{index:03d}"
        )

        if scene_episode.exists():
            raise FileExistsError(
                f"Scene episode already exists: {scene_episode}"
            )

    output = (
        ROOT / "outputs" / "multiscene"
        / "studio" / episode
    )

    submission = (
        ROOT / "outputs" / "studio_submissions"
        / "multiscene" / episode
    )

    if output.exists() or submission.exists():
        raise FileExistsError(
            "Episode already exists. Choose a new episode ID."
        )

    runtime_request = {
        "episode": episode,
        "language": story["language"],
        "voice_backend": casting["voice_backend"],
        "story": {
            "cast": {
                item["speaker"]: item["character_id"]
                for item in casting["characters"]
            },
            "voices": {
                item["speaker"]: item["voice_model"]
                for item in casting["characters"]
            }
        }
    }

    runtime = validate_runtime(runtime_request)

    engine = ROOT / "engine" / "multiscene_production_engine.py"

    runtime["checks"].append({
        "name": "Multi-Scene Production Engine",
        "passed": engine.is_file(),
        "detail": str(engine)
    })

    runtime["total_checks"] = len(runtime["checks"])

    runtime["passed_checks"] = sum(
        bool(check["passed"])
        for check in runtime["checks"]
    )

    runtime["failed_checks"] = (
        runtime["total_checks"] - runtime["passed_checks"]
    )

    runtime["passed"] = runtime["failed_checks"] == 0

    return {
        "production_type": "multiscene",
        "episode": episode,
        "language": story["language"],
        "voice_backend": casting["voice_backend"],
        "story": story,
        "casting": casting,
        "threads": threads,
        "total_scenes": len(story["scenes"]),
        "total_stages": len(story["scenes"]) * 5,
        "submission": submission,
        "output": output,
        "runtime": runtime
    }


def save_multiscene_submission(request):

    if not request["runtime"]["passed"]:
        raise RuntimeError("Runtime validation failed")

    folder = request["submission"]

    folder.mkdir(parents=True, exist_ok=False)

    for filename, data in (
        ("story.json", request["story"]),
        ("casting.json", request["casting"])
    ):

        destination = folder / filename
        temporary = destination.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(
                data,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        temporary.replace(destination)

    return folder


def build_multiscene_command(request):

    folder = request["submission"]

    return [
        sys.executable,
        "-u",
        str(ROOT / "engine" / "multiscene_production_engine.py"),
        "--story-file",
        str(folder / "story.json"),
        "--casting-file",
        str(folder / "casting.json"),
        "--episode-prefix",
        request["episode"],
        "--output",
        str(request["output"]),
        "--threads",
        str(request["threads"])
    ]
