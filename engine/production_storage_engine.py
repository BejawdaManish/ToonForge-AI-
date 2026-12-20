import json
import re
import subprocess
import stat
from pathlib import Path

from production_checkpoint_engine import find_recovery_stage
from production_recovery_engine import fingerprint


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def is_reparse_point(path):
    info = path.lstat()

    return (
        path.is_symlink()
        or bool(
            getattr(info, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024)
        )
    )


def cleanup_render_frames(config, dry_run=True):

    print("=" * 60)
    print("TOONFORGE STORAGE MANAGEMENT ENGINE")
    print("=" * 60)

    checkpoint = read_json(
        config.reports / "checkpoint.json"
    )

    quality = read_json(
        config.reports / "quality_report.json"
    )

    production = read_json(
        config.reports / "production_report.json"
    )

    if checkpoint["status"] != "COMPLETED":
        raise RuntimeError("Production incomplete")

    if find_recovery_stage(config, checkpoint) is not None:
        raise RuntimeError("Checkpoint validation failed")

    if quality["status"] != "PASSED":
        raise RuntimeError("Quality validation failed")

    if quality["summary"]["failed"] != 0:
        raise RuntimeError("Quality checks failed")

    if production["status"] != "COMPLETED":
        raise RuntimeError("Production report incomplete")

    if production["episode"] != config.episode_id:
        raise RuntimeError("Episode mismatch")

    if not config.final_video.is_file():
        raise RuntimeError("Final video missing")

    expected_hash = quality["video_sha256"]

    if fingerprint(config.final_video) != expected_hash:
        raise RuntimeError("Final video fingerprint mismatch")

    if production["video_sha256"] != expected_hash:
        raise RuntimeError("Production fingerprint mismatch")

    subprocess.run(
        [
            "ffmpeg", "-nostdin",
            "-v", "error",
            "-xerror",
            "-i", str(config.final_video),
            "-f", "null", "-"
        ],
        check=True
    )

    frames = config.frames

    for parent in (frames, *frames.parents):
        if parent.exists() and is_reparse_point(parent):
            raise RuntimeError("Unsafe directory path")

    if frames.resolve() != config.root.resolve() / "frames":
        raise RuntimeError("Unsafe frames directory")

    candidates = []

    if frames.exists():

        for folder in sorted(frames.iterdir()):

            if is_reparse_point(folder):
                raise RuntimeError("Unsafe render directory")

            if not folder.is_dir():
                continue

            if not re.fullmatch(r"render_[0-9]+", folder.name):
                continue

            for path in sorted(folder.iterdir()):

                if is_reparse_point(path):
                    raise RuntimeError("Unsafe frame path")

                if not path.is_file():
                    continue

                if re.fullmatch(
                    r"frame_[0-9]+\.png",
                    path.name
                ):
                    candidates.append(
                        (path, path.stat().st_size)
                    )

    total_bytes = sum(
        size for _, size in candidates
    )

    report = {
        "episode": config.episode_id,
        "dry_run": dry_run,
        "checkpoint_validated": True,
        "quality_validated": True,
        "video_validated": True,
        "candidate_files": len(candidates),
        "candidate_bytes": total_bytes,
        "candidate_mb": round(
            total_bytes / (1024 * 1024), 2
        ),
        "deleted_files": 0,
        "recovered_bytes": 0,
        "recovered_mb": 0,
        "status": "PREVIEW" if dry_run else "RUNNING"
    }

    report_path = (
        config.reports / "storage_cleanup_report.json"
    )

    def save_report():
        temporary = report_path.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(report, indent=4),
            encoding="utf-8"
        )

        temporary.replace(report_path)

    if not dry_run:

        save_report()

        try:

            for path, size in candidates:

                if is_reparse_point(path.parent):
                    raise RuntimeError("Unsafe parent path")

                if is_reparse_point(path):
                    raise RuntimeError("Unsafe frame path")

                if path.stat().st_size != size:
                    raise RuntimeError("Frame changed")

                path.unlink()

                report["deleted_files"] += 1
                report["recovered_bytes"] += size

            report["status"] = "COMPLETED"

        except BaseException as error:

            report["status"] = "FAILED"
            report["error"] = str(error)

            raise

        finally:

            report["recovered_mb"] = round(
                report["recovered_bytes"]
                / (1024 * 1024), 2
            )

            save_report()

    for key, value in report.items():
        print(key.upper(), ":", value)

    print("TOONFORGE STORAGE MANAGEMENT SUCCESS")

    return report
