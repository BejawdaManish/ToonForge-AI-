import json
from pathlib import Path

from speech_verification_engine import (
    SpeechVerificationEngine
)

from subtitle_audio_provenance_engine import (
    verify_bound_episode,
    audio_sha256
)

from verified_subtitle_alignment_engine import (
    align_episode_dialogues
)

from subtitle_synchronization_validator import (
    validate_synchronization
)

from speech_metrics_engine import (
    calculate_speech_metrics
)

from speech_normalization_engine import (
    tokenize_speech
)


def synchronize_episode(
    episode_directory,
    language="hi",
    verifier=None
):

    episode = Path(episode_directory).resolve()
    audio = episode / "audio"

    if language not in {"hi", "en"}:
        raise ValueError("Unsupported language")

    timeline_path = audio / "timeline.json"
    manifest_path = audio / "audio_manifest.json"

    protected = {
        path: audio_sha256(path)
        for path in audio.rglob("*")
        if path.is_file()
    }

    timeline = json.loads(
        timeline_path.read_text(encoding="utf-8-sig")
    )

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8-sig")
    )

    if not isinstance(timeline, list) or not timeline:
        raise ValueError("Invalid episode timeline")

    if manifest["total_lines"] != len(timeline):
        raise ValueError("Manifest dialogue count mismatch")

    for index, entry in enumerate(timeline):

        if entry["index"] != index:
            raise ValueError("Invalid dialogue sequence")

        if entry["audio"] != f"line_{index}.wav":
            raise ValueError("Audio filename mismatch")

    if verifier is None:

        verifier = SpeechVerificationEngine(
            cpu_threads=4
        )

    verified = verify_bound_episode(
        verifier,
        audio,
        timeline,
        language=language
    )

    aligned = align_episode_dialogues(
        verified,
        timeline,
        manifest["duration"]
    )

    validation = validate_synchronization(
        aligned,
        timeline,
        audio
    )

    for dialogue in aligned["dialogues"]:

        metrics = calculate_speech_metrics(
            dialogue["expected"],
            dialogue["transcribed"]
        )

        if metrics != dialogue["metrics"]:
            raise ValueError("Speech metrics mismatch")

        timestamp_text = " ".join(
            word["word"]
            for word in dialogue["word_timestamps"]
        )

        if tokenize_speech(timestamp_text) != tokenize_speech(
            dialogue["transcribed"]
        ):
            raise ValueError("Timestamp transcription mismatch")

        if dialogue["status"] not in {
            "EXACT_MATCH",
            "REVIEW_REQUIRED",
            "NO_SPEECH_DETECTED"
        }:
            raise ValueError("Invalid verification status")

        if dialogue["status"] == "NO_SPEECH_DETECTED":

            if tokenize_speech(dialogue["transcribed"]):
                raise ValueError("Inconsistent no-speech status")

        dialogue["word_level_timing_eligible"] = (
            dialogue["exact_match"]
            and dialogue["audio_identity_verified"]
            and dialogue["alignment_valid"]
            and not dialogue["review_required"]
        )

        dialogue["subtitle_timing_mode"] = (
            "verified_word_level"
            if dialogue["word_level_timing_eligible"]
            else "dialogue_level_review_required"
        )

    current = {
        path: audio_sha256(path)
        for path in audio.rglob("*")
        if path.is_file()
    }

    if current != protected:
        raise RuntimeError("Protected audio files changed")

    eligible = sum(
        item["word_level_timing_eligible"]
        for item in aligned["dialogues"]
    )

    return {
        **aligned,
        "schema_version": "1.0",
        "episode": episode.name,
        "language": language,
        "validation": validation,
        "timeline_sha256": protected[timeline_path],
        "manifest_sha256": protected[manifest_path],
        "word_level_eligible_dialogues": eligible,
        "review_required_dialogues": (
            len(timeline) - eligible
        ),
        "protected_audio_files": len(protected),
        "audio_files_preserved": True,
        "production_ready": False,
        "status": "PASSED",
    }
