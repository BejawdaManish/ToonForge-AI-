from copy import deepcopy

from services.checkpoint_reader import (
    read_checkpoint,
    STAGES
)

from services.production_request import (
    build_production_request,
    build_production_command
)

from services.runtime_validator import validate_runtime


def build_resume_request(
    episode,
    language,
    voice_backend,
    threads=8,
    model="qwen2.5:7b",
    episodes_root=None,
    subtitle_style="viral",
    advanced_voice=None
):

    checkpoint = read_checkpoint(
        episode,
        episodes_root
    )

    if not checkpoint["can_resume"]:

        raise RuntimeError(
            "Episode cannot be resumed: "
            + checkpoint["status"]
        )

    story = deepcopy(checkpoint["manual_story"])

    characters = story.get("cast", {})

    voices = story.get("voices", {})

    if set(characters) != {"A", "B"}:

        raise ValueError(
            "Checkpoint character assignments missing"
        )

    if set(voices) != {"A", "B"}:

        raise ValueError(
            "Checkpoint voice assignments missing"
        )

    casting = {
        "language": language,
        "voice_backend": voice_backend,
        "characters": [
            {
                "speaker": speaker,
                "character_id": characters[speaker],
                "voice_model": voices[speaker]
            }
            for speaker in ("A", "B")
        ]
    }

    request = build_production_request(
        episode=episode,
        story=story,
        casting=casting,
        language=language,
        voice_backend=voice_backend,
        threads=threads,
        model=model,
        subtitle_style=subtitle_style,
        advanced_voice=advanced_voice
    )

    request["recovery_stage"] = (
        checkpoint["recovery_stage"]
    )

    request["completed_stages"] = (
        checkpoint["completed_stages"]
    )

    request["prompt"] = checkpoint["prompt"]

    request["mode"] = "resume"

    return request


def build_resume_command(
    request,
    destination_root=None
):

    if request.get("mode") != "resume":

        raise ValueError("Invalid recovery request")

    stage = request.get("recovery_stage")

    if stage not in STAGES:

        raise ValueError("Invalid recovery stage")

    report = validate_runtime(request)

    if not report["passed"]:

        failed = [
            check["name"]
            for check in report["checks"]
            if not check["passed"]
        ]

        raise RuntimeError(
            "Missing dependencies: "
            + ", ".join(failed)
        )

    command = build_production_command(
        request,
        destination_root=destination_root
    )

    prompt_index = command.index("--prompt") + 1

    command[prompt_index] = request["prompt"]

    command.extend([
        "--from-stage",
        stage
    ])

    return command
