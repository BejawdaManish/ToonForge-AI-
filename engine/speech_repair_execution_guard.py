import json
import hashlib

from pathlib import Path


PROTECTED_STAGES = ("story", "audio")


def file_hash(path):

    with Path(path).open("rb") as stream:
        return hashlib.file_digest(
            stream, "sha256"
        ).hexdigest()


def protected_fingerprints(config):

    files = [config.story]

    files.extend(
        path for path in config.audio.rglob("*")
        if path.is_file()
    )

    return {
        path.relative_to(config.root).as_posix():
        file_hash(path)
        for path in sorted(files)
    }


def validate_repair_guard(
    config,
    checkpoint,
    prompt=None,
    from_stage=None,
    story_file=None,
    adopt_existing=False
):

    marker = (
        config.reports / "repair_preparation_report.json"
    )

    protection = checkpoint.get("repair_protection")

    if not marker.exists() and protection is None:
        return False

    if not marker.is_file():
        raise RuntimeError("REPAIR GUARD: Missing repair report")

    if not isinstance(protection, dict):
        raise RuntimeError("REPAIR GUARD: Protection not initialized")

    report = json.loads(
        marker.read_text(encoding="utf-8-sig")
    )

    if report["status"] != "PASSED":
        raise RuntimeError("REPAIR GUARD: Invalid repair report")

    if report["repair_episode"] != config.episode_id:
        raise RuntimeError("REPAIR GUARD: Episode mismatch")

    if config.language != "hi":
        raise RuntimeError("REPAIR GUARD: Language mismatch")

    if config.voice_backend != "indic-parler":
        raise RuntimeError("REPAIR GUARD: Voice backend mismatch")

    if checkpoint.get("story_mode") != "MANUAL":
        raise RuntimeError("REPAIR GUARD: Invalid story mode")

    if adopt_existing:
        raise RuntimeError("REPAIR GUARD: Adoption prohibited")

    if story_file is not None:
        raise RuntimeError("REPAIR GUARD: Story import prohibited")

    if prompt and prompt != checkpoint.get("prompt"):
        raise RuntimeError("REPAIR GUARD: Prompt change prohibited")

    if from_stage in PROTECTED_STAGES:
        raise RuntimeError(
            "REPAIR GUARD: Story and audio regeneration prohibited"
        )

    if file_hash(marker) != protection["report_sha256"]:
        raise RuntimeError("REPAIR GUARD: Repair report changed")

    if checkpoint.get("prompt") != protection["prompt"]:
        raise RuntimeError("REPAIR GUARD: Protected prompt changed")

    if checkpoint.get("manual_story") != protection["manual_story"]:
        raise RuntimeError("REPAIR GUARD: Manual story changed")

    for stage in PROTECTED_STAGES:

        record = checkpoint["stages"][stage]

        if record["status"] != "COMPLETED":
            raise RuntimeError(
                f"REPAIR GUARD: Protected stage invalid: {stage}"
            )

        if record["fingerprints"] != protection["stages"][stage]:
            raise RuntimeError(
                f"REPAIR GUARD: Checkpoint fingerprints changed: {stage}"
            )

    if protected_fingerprints(config) != protection["files"]:
        raise RuntimeError(
            "REPAIR GUARD: Protected story or audio files changed"
        )

    return True


def validate_repair_plan(protected, execution_plan):

    if protected and any(
        stage in PROTECTED_STAGES
        for stage in execution_plan
    ):

        raise RuntimeError(
            "REPAIR GUARD: Unsafe execution plan blocked"
        )
