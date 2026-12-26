from services.checkpoint_reader import read_checkpoint

from services.production_recovery import (
    build_resume_request,
    build_resume_command
)


from advanced_voice_config import AdvancedVoiceConfig


def get_original_settings(command):

    def read_argument(name):

        if name not in command:
            raise ValueError(
                f"Missing original setting: {name}"
            )

        return command[command.index(name) + 1]

    return {
        "advanced_voice": (
            AdvancedVoiceConfig.deserialize(
                read_argument("--advanced-voice")
            )
            if "--advanced-voice" in command
            else None
        ),
        "episode": read_argument("--episode"),
        "language": read_argument("--language"),
        "voice_backend": read_argument("--voice-backend"),
        "threads": int(read_argument("--threads")),
        "model": read_argument("--model"),
        "subtitle_style": (
            read_argument("--subtitle-style")
            if "--subtitle-style" in command
            else "viral"
        )
    }


def prepare_retry(job, episodes_root=None, destination_root=None):

    status = job.snapshot()

    if status["status"] != "failed":

        raise RuntimeError(
            "Only failed production jobs can be retried"
        )

    settings = get_original_settings(job.command)

    if settings["episode"] != status["episode"]:

        raise RuntimeError("Episode mismatch")

    checkpoint = read_checkpoint(
        settings["episode"],
        episodes_root
    )

    if checkpoint["final_video_exists"]:

        raise RuntimeError(
            "Existing final video is protected"
        )

    if not checkpoint["can_resume"]:

        raise RuntimeError(
            "No recoverable checkpoint: "
            + checkpoint["status"]
        )

    request = build_resume_request(
        **settings,
        episodes_root=episodes_root
    )

    command = build_resume_command(
        request,
        destination_root=destination_root
    )

    return request, command
