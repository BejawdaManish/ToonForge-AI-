from copy import deepcopy
from hmac import compare_digest

from subtitle_dependency_fingerprint_engine import (
    build_subtitle_dependencies,
    canonical_sha256,
    DEPENDENCY_VERSION
)


class StaleSubtitleReportError(ValueError):
    pass


def validate_subtitle_dependencies(
    episode_directory,
    synchronization_report,
    saved_dependencies,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    original = deepcopy(saved_dependencies)
    original_sync = deepcopy(synchronization_report)

    if saved_dependencies.get("schema_version") != DEPENDENCY_VERSION:
        raise StaleSubtitleReportError(
            "Dependency schema version mismatch"
        )

    if saved_dependencies.get("status") != "PASSED":
        raise StaleSubtitleReportError(
            "Invalid dependency report status"
        )

    if saved_dependencies.get("production_ready") is not False:
        raise StaleSubtitleReportError(
            "Unexpected production approval"
        )

    payload = {
        key: value
        for key, value in saved_dependencies.items()
        if key not in (
            "dependency_sha256",
            "production_ready",
            "status"
        )
    }

    expected_hash = canonical_sha256(payload)

    stored_hash = saved_dependencies.get(
        "dependency_sha256"
    )

    if not isinstance(stored_hash, str):
        raise StaleSubtitleReportError(
            "Missing dependency fingerprint"
        )

    if not compare_digest(expected_hash, stored_hash):
        raise StaleSubtitleReportError(
            "Dependency report fingerprint mismatch"
        )

    try:

        current = build_subtitle_dependencies(
            episode_directory,
            synchronization_report,
            language=language,
            mode=mode,
            style=style,
            width=width,
            height=height
        )

    except (ValueError, RuntimeError, OSError, KeyError) as error:

        raise StaleSubtitleReportError(
            f"Current dependency validation failed: {error}"
        ) from error

    previous_files = saved_dependencies["file_fingerprints"]
    current_files = current["file_fingerprints"]

    added = sorted(
        set(current_files) - set(previous_files)
    )

    removed = sorted(
        set(previous_files) - set(current_files)
    )

    modified = sorted(
        name
        for name in set(previous_files) & set(current_files)
        if previous_files[name] != current_files[name]
    )

    reasons = []

    if added:
        reasons.append(
            "Added files: " + ", ".join(added)
        )

    if removed:
        reasons.append(
            "Removed files: " + ", ".join(removed)
        )

    if modified:
        reasons.append(
            "Modified files: " + ", ".join(modified)
        )

    if (
        saved_dependencies["configuration_sha256"]
        != current["configuration_sha256"]
    ):
        reasons.append("Subtitle configuration changed")

    if (
        saved_dependencies["synchronization_sha256"]
        != current["synchronization_sha256"]
    ):
        reasons.append("Synchronization report changed")

    if saved_dependencies["episode"] != current["episode"]:
        reasons.append("Episode identity changed")

    if not compare_digest(
        stored_hash,
        current["dependency_sha256"]
    ):
        reasons.append("Unified dependency fingerprint changed")

    if reasons:

        raise StaleSubtitleReportError(
            "STALE SUBTITLE REPORT: "
            + "; ".join(reasons)
        )

    if saved_dependencies != current:
        raise StaleSubtitleReportError(
            "Dependency report reconstruction mismatch"
        )

    if saved_dependencies != original:
        raise RuntimeError("Dependency report modified")

    if synchronization_report != original_sync:
        raise RuntimeError("Synchronization report modified")

    return {
        "valid": True,
        "episode": current["episode"],
        "dependency_sha256": current["dependency_sha256"],
        "validated_dependencies": len(current_files),
        "validated_dialogues": current["total_dialogues"],
        "added_files": added,
        "removed_files": removed,
        "modified_files": modified,
        "stale_report": False,
        "configuration_integrity": True,
        "synchronization_integrity": True,
        "input_reports_preserved": True,
        "production_ready": False,
        "status": "PASSED"
    }
