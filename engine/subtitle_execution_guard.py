from copy import deepcopy
from pathlib import Path

from subtitle_dependency_fingerprint_engine import (
    canonical_sha256
)

from subtitle_stale_report_validator import (
    validate_subtitle_dependencies
)

from subtitle_audio_consistency_validator import (
    validate_audio_timeline_consistency
)

from subtitle_configuration_binding_engine import (
    validate_configuration_binding,
    build_engine_fingerprints
)

from unified_subtitle_integrity_validator import (
    validate_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


GUARD_VERSION = "1.0"


class SubtitleExecutionBlocked(RuntimeError):
    pass


def validate_guard_result(name, result):

    if result.get("status") != "PASSED":
        raise SubtitleExecutionBlocked(
            f"{name}: validation failed"
        )

    if result.get("production_ready") is not False:
        raise SubtitleExecutionBlocked(
            f"{name}: unexpected production approval"
        )

    if "valid" in result and result["valid"] is not True:
        raise SubtitleExecutionBlocked(
            f"{name}: invalid result"
        )


def guard_subtitle_execution(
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

    episode = Path(episode_directory).resolve()

    before = snapshot_episode(episode)

    original_sync = deepcopy(synchronization_report)
    original_report = deepcopy(subtitle_report)
    original_binding = deepcopy(binding)

    engines_before = build_engine_fingerprints()

    configuration = {
        "language": language,
        "mode": mode,
        "style": style,
        "width": width,
        "height": height
    }

    checks = {}

    stage = "initial_validation"

    try:

        stage = "dependency_validation"

        dependencies = validate_subtitle_dependencies(
            episode,
            synchronization_report,
            binding["dependencies"],
            **configuration
        )

        validate_guard_result(stage, dependencies)

        checks[stage] = dependencies

        stage = "audio_consistency"

        audio = validate_audio_timeline_consistency(
            episode
        )

        validate_guard_result(stage, audio)

        if audio["audio_integrity"] is not True:
            raise ValueError("Audio integrity failed")

        if audio["timeline_integrity"] is not True:
            raise ValueError("Timeline integrity failed")

        checks[stage] = audio

        stage = "configuration_binding"

        bound = validate_configuration_binding(
            episode,
            synchronization_report,
            subtitle_report,
            binding,
            **configuration
        )

        validate_guard_result(stage, bound)

        for key in (
            "configuration_integrity",
            "dependency_integrity",
            "engine_integrity",
            "subtitle_report_integrity"
        ):

            if bound[key] is not True:
                raise ValueError(
                    f"Binding validation failed: {key}"
                )

        checks[stage] = bound

        stage = "unified_report_integrity"

        integrity = validate_unified_subtitle_report(
            episode,
            synchronization_report,
            subtitle_report,
            **configuration
        )

        validate_guard_result(stage, integrity)

        if integrity["valid"] is not True:
            raise ValueError("Invalid unified subtitle report")

        checks[stage] = integrity

        stage = "cross_report_consistency"

        summary = subtitle_report["summary"]

        if not (
            summary["total_dialogues"]
            == audio["total_dialogues"]
            == dependencies["validated_dialogues"]
        ):
            raise ValueError("Dialogue count mismatch")

        if summary["frames"] != audio["total_frames"]:
            raise ValueError("Frame count mismatch")

        if summary["fps"] != audio["fps"]:
            raise ValueError("FPS mismatch")

        if summary["resolution"] != [width, height]:
            raise ValueError("Resolution mismatch")

        if abs(
            summary["duration"] - audio["duration"]
        ) > audio["sample_tolerance"]:

            raise ValueError("Duration mismatch")

        checks[stage] = {
            "valid": True,
            "production_ready": False,
            "status": "PASSED"
        }

        stage = "final_dependency_revalidation"

        final_dependencies = validate_subtitle_dependencies(
            episode,
            synchronization_report,
            binding["dependencies"],
            **configuration
        )

        validate_guard_result(
            stage,
            final_dependencies
        )

        if dependencies != final_dependencies:
            raise ValueError(
                "Dependencies changed during validation"
            )

        if build_engine_fingerprints() != engines_before:
            raise ValueError(
                "Engine files changed during validation"
            )

        checks[stage] = final_dependencies

        stage = "input_preservation"

        if synchronization_report != original_sync:
            raise ValueError("Synchronization report modified")

        if subtitle_report != original_report:
            raise ValueError("Subtitle report modified")

        if binding != original_binding:
            raise ValueError("Configuration binding modified")

        checks[stage] = {
            "valid": True,
            "production_ready": False,
            "status": "PASSED"
        }

    except Exception as error:

        raise SubtitleExecutionBlocked(
            f"SUBTITLE EXECUTION BLOCKED [{stage}]: {error}"
        ) from error

    finally:

        if snapshot_episode(episode) != before:
            raise SubtitleExecutionBlocked(
                "Protected production files changed"
            )

    payload = {
        "schema_version": GUARD_VERSION,
        "episode": episode.name,
        "configuration": configuration,
        "binding_sha256": binding["binding_sha256"],
        "dependency_sha256": binding["dependency_sha256"],
        "subtitle_report_sha256": canonical_sha256(
            subtitle_report
        ),
        "total_checks": len(checks),
        "passed_checks": len(checks),
        "failed_checks": 0,
        "validated_dialogues": audio["total_dialogues"],
        "validated_dependencies": dependencies[
            "validated_dependencies"
        ],
        "validated_engines": bound["validated_engines"],
        "validated_audio_samples": audio["expected_samples"],
        "protected_files": len(before),
        "checks": checks,
        "input_reports_preserved": True,
        "production_files_modified": False,
        "preview_render_allowed": True,
        "production_execution_allowed": False,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }

    return {
        **payload,
        "guard_sha256": canonical_sha256(payload)
    }
