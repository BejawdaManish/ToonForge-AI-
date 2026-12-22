from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from subtitle_dependency_fingerprint_engine import (
    canonical_sha256,
    build_subtitle_dependencies
)

from subtitle_stale_report_validator import (
    validate_subtitle_dependencies
)


BINDING_VERSION = "1.0"

ENGINE_DIRECTORY = Path(__file__).resolve().parent


def build_engine_fingerprints():

    files = sorted(
        path for path in ENGINE_DIRECTORY.glob("*.py")
        if (
            "subtitle" in path.name
            or "hinglish" in path.name
            or "speech_normalization" in path.name
            or "unified_presentation" in path.name
        )
        and not path.name.startswith((
            "test_",
            "inspect_",
            "diagnose_",
            "generate_",
            "render_"
        ))
    )

    if not files:
        raise RuntimeError("Missing subtitle engines")

    return {
        path.name: audio_sha256(path)
        for path in files
    }


def bind_subtitle_configuration(
    episode_directory,
    synchronization_report,
    subtitle_report,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    original = deepcopy(subtitle_report)
    original_sync = deepcopy(synchronization_report)

    if subtitle_report["status"] != "PASSED":
        raise ValueError("Invalid subtitle report status")

    if subtitle_report["production_ready"] is not False:
        raise ValueError("Unexpected production approval")

    if subtitle_report["render_verified"] is not False:
        raise ValueError("Unexpected rendering approval")

    dependencies = build_subtitle_dependencies(
        episode_directory,
        synchronization_report,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    if subtitle_report["episode"] != dependencies["episode"]:
        raise ValueError("Episode identity mismatch")

    if subtitle_report["configuration"] != dependencies["configuration"]:
        raise ValueError("Subtitle configuration mismatch")

    if subtitle_report["language"] != language:
        raise ValueError("Language mismatch")

    if subtitle_report["style_name"] != style:
        raise ValueError("Style mismatch")

    if subtitle_report["timeline_sha256"] != (
        dependencies["file_fingerprints"]["audio/timeline.json"]
    ):
        raise ValueError("Timeline fingerprint mismatch")

    if subtitle_report["manifest_sha256"] != (
        dependencies["file_fingerprints"]["audio/audio_manifest.json"]
    ):
        raise ValueError("Manifest fingerprint mismatch")

    engines = build_engine_fingerprints()

    binding = {
        "schema_version": BINDING_VERSION,
        "episode": dependencies["episode"],
        "configuration_sha256": dependencies[
            "configuration_sha256"
        ],
        "dependency_sha256": dependencies[
            "dependency_sha256"
        ],
        "subtitle_report_sha256": canonical_sha256(
            subtitle_report
        ),
        "engine_fingerprints": engines,
        "engine_sha256": canonical_sha256(engines),
        "total_engines": len(engines),
        "dependencies": dependencies
    }

    if subtitle_report != original:
        raise RuntimeError("Subtitle report modified")

    if synchronization_report != original_sync:
        raise RuntimeError("Synchronization report modified")

    return {
        **binding,
        "binding_sha256": canonical_sha256(binding),
        "production_ready": False,
        "status": "PASSED"
    }


def validate_configuration_binding(
    episode_directory,
    synchronization_report,
    subtitle_report,
    binding,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    original = deepcopy(binding)

    if binding["schema_version"] != BINDING_VERSION:
        raise ValueError("Binding version mismatch")

    if binding["status"] != "PASSED":
        raise ValueError("Invalid binding status")

    if binding["production_ready"] is not False:
        raise ValueError("Unexpected binding approval")

    if canonical_sha256(subtitle_report) != (
        binding["subtitle_report_sha256"]
    ):
        raise ValueError("Subtitle report fingerprint mismatch")

    if build_engine_fingerprints() != (
        binding["engine_fingerprints"]
    ):
        raise ValueError("Subtitle engine implementation changed")

    validate_subtitle_dependencies(
        episode_directory,
        synchronization_report,
        binding["dependencies"],
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    expected = bind_subtitle_configuration(
        episode_directory,
        synchronization_report,
        subtitle_report,
        language=language,
        mode=mode,
        style=style,
        width=width,
        height=height
    )

    if binding != expected:
        raise ValueError("Configuration binding mismatch")

    if binding != original:
        raise RuntimeError("Input binding modified")

    return {
        "valid": True,
        "episode": binding["episode"],
        "binding_sha256": binding["binding_sha256"],
        "validated_engines": binding["total_engines"],
        "configuration_integrity": True,
        "dependency_integrity": True,
        "engine_integrity": True,
        "subtitle_report_integrity": True,
        "production_ready": False,
        "status": "PASSED"
    }
