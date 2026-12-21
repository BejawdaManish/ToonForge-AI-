import shutil
import re

from pathlib import Path

from production_config import ProductionConfig

from production_checkpoint_engine import (
    load_checkpoint,
    save_checkpoint,
    verify_stage,
    stage_fingerprints,
    find_recovery_stage
)

from dialogue_regeneration_manager import (
    snapshot,
    sha256,
    read_json,
    write_json
)


def prepare_repair_workspace(
    source_episode,
    workspace,
    repair_episode
):

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+", repair_episode
    ):
        raise ValueError("Invalid repair episode ID")

    source_episode = Path(source_episode).resolve()
    workspace = Path(workspace).resolve()

    source_config = ProductionConfig(
        episode_id=source_episode.name,
        language="hi",
        voice_backend="indic-parler"
    )

    if source_config.root.resolve() != source_episode:
        raise ValueError("Source episode path mismatch")

    repair = ProductionConfig(
        episode_id=repair_episode,
        language="hi",
        voice_backend="indic-parler"
    )

    if repair.root.exists():
        raise FileExistsError(repair.root)

    if repair.root.resolve() == source_episode:
        raise ValueError("Original episode is protected")

    mixed = workspace / "mixed_reconstruction"

    audio = mixed / "audio"

    mixing = read_json(
        mixed / "mixing_integration_report.json"
    )

    approval = read_json(
        workspace / "approved_candidate.json"
    )

    regeneration = read_json(
        workspace / "regeneration_report.json"
    )

    integration = read_json(
        workspace / "reconstruction/integration_report.json"
    )

    manifest = read_json(
        audio / "audio_manifest.json"
    )

    if mixing["status"] != "PASSED":
        raise ValueError("Audio mixing not validated")

    if integration["status"] != "PASSED":
        raise ValueError("Reconstruction not validated")

    if approval["approved"] is not True:
        raise ValueError("Manual approval required")

    if approval["manual_review"] != "APPROVED_BY_USER":
        raise ValueError("Manual approval missing")

    if approval["replacement_applied"]:
        raise ValueError("Replacement already applied")

    if Path(regeneration["source_episode"]).resolve() != source_episode:
        raise ValueError("Source episode mismatch")

    for report in (mixing, approval, integration):

        if report["episode"] != source_episode.name:
            raise ValueError("Episode identity mismatch")

        if report["candidate"] != approval["candidate"]:
            raise ValueError("Candidate identity mismatch")

        if report["dialogue_index"] != approval["dialogue_index"]:
            raise ValueError("Dialogue index mismatch")

    if sha256(source_config.story) != (
        regeneration["source_story_sha256"]
    ):
        raise ValueError("Source story changed")

    index = approval["dialogue_index"]

    if sha256(
        source_config.audio / f"line_{index}.wav"
    ) != regeneration["source_audio_sha256"]:
        raise ValueError("Source dialogue changed")

    if sha256(Path(approval["audio"])) != approval["audio_sha256"]:
        raise ValueError("Approved candidate changed")

    if manifest["voice_backend"] != "indic-parler":
        raise ValueError("Voice backend mismatch")

    if manifest["audio_mixing"] is not True:
        raise ValueError("Audio mixing required")

    if sha256(audio / "conversation_mixed.wav") != (
        mixing["mixed_audio_sha256"]
    ):
        raise ValueError("Mixed audio integrity mismatch")

    if manifest["mixed_audio_sha256"] != (
        mixing["mixed_audio_sha256"]
    ):
        raise ValueError("Manifest hash mismatch")

    if sha256(audio / "conversation.wav") != (
        mixing["speech_sha256"]
    ):
        raise ValueError("Conversation audio changed")

    if sha256(audio / f"line_{index}.wav") != (
        integration["processed_audio_sha256"]
    ):
        raise ValueError("Replacement audio changed")

    total_lines = manifest["total_lines"]

    if not 0 <= index < total_lines:
        raise ValueError("Invalid replacement index")

    for line_index in range(total_lines):

        if line_index == index:
            continue

        for extension in ("wav", "json"):

            name = f"line_{line_index}.{extension}"

            if sha256(audio / name) != sha256(
                source_config.audio / name
            ):
                raise ValueError(
                    f"Preserved dialogue changed: {name}"
                )

    source_checkpoint = load_checkpoint(source_config)

    if source_checkpoint["status"] != "COMPLETED":
        raise ValueError("Source production incomplete")

    if source_checkpoint["story_mode"] != "MANUAL":
        raise ValueError("Only manual stories supported")

    if not source_checkpoint.get("manual_story"):
        raise ValueError("Manual story metadata missing")

    if not source_checkpoint.get("prompt"):
        raise ValueError("Source prompt missing")

    if find_recovery_stage(
        source_config, source_checkpoint
    ) is not None:
        raise ValueError("Source checkpoint unhealthy")

    protected_original = snapshot(source_episode)
    protected_workspace = snapshot(workspace)

    filenames = [
        "audio_manifest.json",
        "conversation.wav",
        "conversation_mixed.wav",
        "timeline.json",
        "mouth_cues.json",
        "mix_report.json"
    ]

    for line_index in range(total_lines):

        filenames.extend([
            f"line_{line_index}.wav",
            f"line_{line_index}.json"
        ])

    for name in filenames:

        if not (audio / name).is_file():
            raise FileNotFoundError(audio / name)

    repair.root.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        repair.prepare()

        shutil.copy2(
            source_config.story,
            repair.story
        )

        for name in filenames:

            shutil.copy2(
                audio / name,
                repair.audio / name
            )

            if sha256(audio / name) != sha256(
                repair.audio / name
            ):
                raise RuntimeError(
                    f"Copied audio mismatch: {name}"
                )

        checkpoint = load_checkpoint(repair)

        checkpoint["prompt"] = source_checkpoint["prompt"]

        checkpoint["story_mode"] = "MANUAL"

        checkpoint["manual_story"] = (
            source_checkpoint["manual_story"]
        )

        checkpoint["status"] = "PENDING"
        checkpoint["current_stage"] = None

        for stage in ("story", "audio"):

            verify_stage(repair, stage)

            checkpoint["stages"][stage].update({
                "status": "COMPLETED",
                "fingerprints": stage_fingerprints(
                    repair, stage
                ),
                "adopted": True
            })

        recovery = find_recovery_stage(
            repair, checkpoint
        )

        if recovery != "cast":
            raise RuntimeError(
                f"Unexpected recovery stage: {recovery}"
            )

        save_checkpoint(repair, checkpoint)

        saved = load_checkpoint(repair)

        if find_recovery_stage(repair, saved) != "cast":
            raise RuntimeError("Saved checkpoint invalid")

        if snapshot(source_episode) != protected_original:
            raise RuntimeError("Original episode changed")

        if snapshot(workspace) != protected_workspace:
            raise RuntimeError("Regeneration workspace changed")

        if repair.final_video.exists():
            raise RuntimeError("Unexpected final video")

        report = {
            "status": "PASSED",
            "source_episode": source_episode.name,
            "repair_episode": repair_episode,
            "candidate": approval["candidate"],
            "dialogue_index": index,
            "adopted_stages": ["story", "audio"],
            "pending_stages": [
                "cast",
                "animation",
                "camera",
                "environment",
                "render",
                "subtitle",
                "quality"
            ],
            "recovery_stage": "cast",
            "copied_audio_files": len(filenames),
            "frames": manifest["total_frames"],
            "duration": manifest["duration"],
            "mouth_cues": manifest["total_cues"],
            "mixed_audio_sha256": sha256(
                repair.audio / "conversation_mixed.wav"
            ),
            "original_episode_preserved": True,
            "regeneration_workspace_preserved": True,
            "final_video_generated": False,
            "failed": 0
        }

        write_json(
            repair.reports / "repair_preparation_report.json",
            report
        )

        from speech_repair_execution_guard import (
            protected_fingerprints,
            validate_repair_guard
        )

        saved["repair_protection"] = {
            "report_sha256": sha256(
                repair.reports / "repair_preparation_report.json"
            ),
            "prompt": saved["prompt"],
            "manual_story": saved["manual_story"],
            "stages": {
                stage: saved["stages"][stage]["fingerprints"]
                for stage in ("story", "audio")
            },
            "files": protected_fingerprints(repair)
        }

        validate_repair_guard(repair, saved)

        save_checkpoint(repair, saved)

        return report

    except BaseException:

        shutil.rmtree(repair.root)

        raise
