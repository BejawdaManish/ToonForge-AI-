import json
import hashlib

from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256,
    validate_bound_audio
)

from unified_subtitle_config_engine import (
    resolve_subtitle_configuration
)


DEPENDENCY_VERSION = "1.0"


def canonical_sha256(value):

    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    ).encode("utf-8")

    return hashlib.sha256(payload).hexdigest()


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def build_subtitle_dependencies(
    episode_directory,
    synchronization_report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    episode = Path(episode_directory).resolve()

    original_sync = deepcopy(synchronization_report)

    if synchronization_report["status"] != "PASSED":
        raise ValueError("Invalid synchronization status")

    if synchronization_report["production_ready"] is not False:
        raise ValueError("Unexpected production approval")

    if synchronization_report["episode"] != episode.name:
        raise ValueError("Episode identity mismatch")

    if synchronization_report["language"] != language:
        raise ValueError("Language mismatch")

    if synchronization_report["validation"]["valid"] is not True:
        raise ValueError("Invalid synchronization validation")

    required_files = [
        "story.json",
        "audio/timeline.json",
        "audio/audio_manifest.json"
    ]

    fingerprints = {}

    for relative in required_files:

        path = episode / relative

        if not path.is_file():
            raise FileNotFoundError(path)

        fingerprints[relative] = audio_sha256(path)

    story = read_json(episode / "story.json")

    timeline = read_json(
        episode / "audio/timeline.json"
    )

    manifest = read_json(
        episode / "audio/audio_manifest.json"
    )

    if (
        synchronization_report["timeline_sha256"]
        != fingerprints["audio/timeline.json"]
    ):
        raise ValueError("Stale synchronization timeline")

    if (
        synchronization_report["manifest_sha256"]
        != fingerprints["audio/audio_manifest.json"]
    ):
        raise ValueError("Stale synchronization manifest")

    dialogues = synchronization_report["dialogues"]

    if not (
        len(story["dialogue"])
        == len(timeline)
        == len(dialogues)
        == manifest["total_lines"]
        == synchronization_report["total_dialogues"]
    ):
        raise ValueError("Dialogue count mismatch")

    configuration = resolve_subtitle_configuration(
        story,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height,
        fps=manifest["fps"]
    )

    if not configuration["unified_pipeline_supported"]:
        raise ValueError("Unsupported unified configuration")

    for index, (line, spoken, verified) in enumerate(
        zip(story["dialogue"], timeline, dialogues)
    ):

        if spoken["index"] != index:
            raise ValueError("Invalid timeline sequence")

        if verified["index"] != index:
            raise ValueError("Invalid synchronization sequence")

        if line["text"] != spoken["text"]:
            raise ValueError("Story dialogue mismatch")

        if line["speaker"] != spoken["speaker"]:
            raise ValueError("Story speaker mismatch")

        if verified["expected"] != spoken["text"]:
            raise ValueError("Verified dialogue mismatch")

        relative = f"audio/line_{index}.wav"

        if spoken["audio"] != f"line_{index}.wav":
            raise ValueError("Invalid audio filename")

        audio_path = episode / relative

        validate_bound_audio(verified, audio_path)

        fingerprints[relative] = audio_sha256(audio_path)

    audio_directory = episode / "audio"

    for path in sorted(audio_directory.rglob("*")):

        if path.is_file():

            relative = path.relative_to(
                episode
            ).as_posix()

            current_hash = audio_sha256(path)

            if relative in fingerprints:

                if fingerprints[relative] != current_hash:
                    raise RuntimeError(
                        "Audio dependency changed during inspection"
                    )

            fingerprints[relative] = current_hash

    for relative, expected in fingerprints.items():

        if audio_sha256(episode / relative) != expected:
            raise RuntimeError(
                f"Dependency changed: {relative}"
            )

    if synchronization_report != original_sync:
        raise RuntimeError("Synchronization report modified")

    dependencies = {
        "schema_version": DEPENDENCY_VERSION,
        "episode": episode.name,
        "language": language,
        "configuration": configuration,
        "configuration_sha256": canonical_sha256(
            configuration
        ),
        "synchronization_sha256": canonical_sha256(
            synchronization_report
        ),
        "file_fingerprints": fingerprints,
        "total_dependencies": len(fingerprints),
        "total_dialogues": len(dialogues)
    }

    return {
        **dependencies,
        "dependency_sha256": canonical_sha256(
            dependencies
        ),
        "production_ready": False,
        "status": "PASSED"
    }
