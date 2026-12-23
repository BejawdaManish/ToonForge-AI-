import json
import shutil
import tempfile

from pathlib import Path

import audio_engine

from audio_reconstruction_engine import reconstruct_audio

from dialogue_regeneration_manager import (
    sha256,
    snapshot,
    read_json,
    write_json
)

from speech_verification_engine import (
    SpeechVerificationEngine
)


def reconstruct_approved_dialogue(
    episode,
    workspace,
    verifier=None,
    approved_processed_sha256=None
):

    episode = Path(episode).resolve()
    workspace = Path(workspace).resolve()

    if (
        episode == workspace
        or episode in workspace.parents
        or workspace in episode.parents
    ):
        raise ValueError("Unsafe reconstruction workspace")

    approval = read_json(
        workspace / "approved_candidate.json"
    )

    regeneration = read_json(
        workspace / "regeneration_report.json"
    )

    if approval["approved"] is not True:
        raise ValueError("Candidate not approved")

    if approval["manual_review"] != "APPROVED_BY_USER":
        raise ValueError("Manual approval required")

    if approval["replacement_applied"]:
        raise ValueError("Replacement already applied")

    if Path(regeneration["source_episode"]).resolve() != episode:
        raise ValueError("Source episode mismatch")

    if approval["episode"] != episode.name:
        raise ValueError("Episode mismatch")

    index = approval["dialogue_index"]

    if index != regeneration["dialogue_index"]:
        raise ValueError("Dialogue index mismatch")

    story = read_json(episode / "story.json")

    source = episode / "audio"

    manifest = read_json(
        source / "audio_manifest.json"
    )

    if not 0 <= index < len(story["dialogue"]):
        raise ValueError("Invalid dialogue index")

    line = story["dialogue"][index]

    for key, expected in {
        "speaker": line["speaker"],
        "expected": line["text"],
        "emotion": line.get("emotion", "neutral"),
        "voice": manifest["selected_voices"][line["speaker"]]
    }.items():

        if approval[key] != expected:
            raise ValueError(f"Approval {key} mismatch")

    if sha256(episode / "story.json") != (
        regeneration["source_story_sha256"]
    ):
        raise ValueError("Original story changed")

    if sha256(source / f"line_{index}.wav") != (
        regeneration["source_audio_sha256"]
    ):
        raise ValueError("Original dialogue changed")

    selected = [
        candidate
        for candidate in regeneration["candidates"]
        if candidate["candidate"] == approval["candidate"]
    ]

    if len(selected) != 1:
        raise ValueError("Approved candidate missing")

    candidate = selected[0]

    if candidate["status"] not in (
        "EXACT_MATCH", "REVIEW_REQUIRED"
    ):
        raise ValueError("Candidate is not usable")

    raw_audio = Path(approval["audio"]).resolve()

    expected_audio = (
        workspace
        / candidate["candidate"]
        / f"line_{index}_raw.wav"
    ).resolve()

    if raw_audio != expected_audio:
        raise ValueError("Candidate path mismatch")

    if workspace not in raw_audio.parents:
        raise ValueError("Unsafe candidate path")

    if sha256(raw_audio) != approval["audio_sha256"]:
        raise ValueError("Approved audio changed")

    if approval["audio_sha256"] != candidate["audio_sha256"]:
        raise ValueError("Candidate hash mismatch")

    destination = workspace / "reconstruction"

    if destination.exists():
        raise FileExistsError(destination)

    protected_episode = snapshot(episode)
    protected_workspace = snapshot(workspace)

    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise FileNotFoundError("FFmpeg unavailable")

    if not audio_engine.RHUBARB.is_file():
        raise FileNotFoundError("Rhubarb unavailable")

    if manifest["voice_backend"] != "indic-parler":
        raise ValueError("Unsupported voice backend")

    verifier = (
        verifier if verifier is not None
        else SpeechVerificationEngine(cpu_threads=4)
    )

    temporary = Path(tempfile.mkdtemp(
        prefix=".reconstruction_",
        dir=workspace
    ))

    previous_settings = (
        audio_engine.LANGUAGE,
        audio_engine.SAMPLE_RATE,
        audio_engine.FPS
    )

    try:

        processed = temporary / "processed_replacement"
        processed.mkdir()

        audio_engine.LANGUAGE = "hi"
        audio_engine.SAMPLE_RATE = manifest["sample_rate"]
        audio_engine.FPS = manifest["fps"]

        audio_engine.process_line(
            index=index,
            line=line,
            folder=processed,
            ffmpeg=ffmpeg,
            speech_folder=raw_audio.parent,
            enhance=manifest.get(
                "audio_enhancements", False
            )
        )

        processed_audio = (
            processed / f"line_{index}.wav"
        )

        verification = verifier.verify_dialogue(
            processed_audio,
            line["text"],
            language="hi"
        )

        verification["audio"] = (
            f"processed_replacement/line_{index}.wav"
        )

        write_json(
            processed / "speech_verification.json",
            verification
        )

        processed_digest = sha256(processed_audio)
        manually_reviewed = False

        if verification["status"] == "REVIEW_REQUIRED":

            if approved_processed_sha256 != processed_digest:

                if snapshot(episode) != protected_episode:
                    raise RuntimeError("Original episode changed")

                for filename, digest in protected_workspace.items():
                    if sha256(workspace / filename) != digest:
                        raise RuntimeError(
                            "Protected regeneration file changed"
                        )

                review_audio = workspace / "processed_review.wav"
                review_report = workspace / "processed_review.json"

                shutil.copy2(processed_audio, review_audio)

                if sha256(review_audio) != processed_digest:
                    raise RuntimeError("Review audio integrity mismatch")

                write_json(review_report, {
                    "status": "AWAITING_PROCESSED_AUDIO_APPROVAL",
                    "audio_sha256": processed_digest,
                    "verification": verification
                })

                return {
                    "status": "AWAITING_PROCESSED_AUDIO_APPROVAL"
                }

            manually_reviewed = True

        elif verification["status"] != "EXACT_MATCH":

            raise ValueError("Processed speech is not usable")

        reconstructed = temporary / "reconstructed_audio"

        reconstruction = reconstruct_audio(
            source,
            reconstructed,
            processed,
            index
        )

        if reconstruction["status"] != "PASSED":
            raise RuntimeError("Audio reconstruction failed")

        for filename, digest in protected_workspace.items():

            if sha256(workspace / filename) != digest:
                raise RuntimeError(
                    "Protected regeneration file changed"
                )

        if snapshot(episode) != protected_episode:
            raise RuntimeError("Original episode changed")

        report = {
            "status": "PASSED",
            "episode": episode.name,
            "candidate": approval["candidate"],
            "dialogue_index": index,
            "manual_approval": True,
            "processed_verification": verification["status"],
            "processed_manual_approval": manually_reviewed,
            "processed_approval_sha256": (
                processed_digest if manually_reviewed else None
            ),
            "wer_percent": verification["metrics"]["wer_percent"],
            "cer_percent": verification["metrics"]["cer_percent"],
            "processed_audio_sha256": sha256(processed_audio),
            "original_episode_preserved": True,
            "original_files_protected": len(protected_episode),
            "approved_candidate_preserved": True,
            "reconstruction": reconstruction,
            "audio_mixing_pending": True,
            "replacement_applied_to_original": False,
            "failed": 0
        }

        write_json(
            temporary / "integration_report.json",
            report
        )

        if destination.exists():
            raise FileExistsError(destination)

        temporary.rename(destination)

        return report

    finally:

        (
            audio_engine.LANGUAGE,
            audio_engine.SAMPLE_RATE,
            audio_engine.FPS
        ) = previous_settings

        if temporary.exists():
            shutil.rmtree(temporary)
