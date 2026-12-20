import json
import sys
import tempfile

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

from production_storage_engine import cleanup_render_frames


def write_json(path, data):
    path.write_text(
        json.dumps(data),
        encoding="utf-8"
    )


def run_test(name, mode):

    with tempfile.TemporaryDirectory() as temp:

        root = Path(temp)
        frames = root / "frames"
        reports = root / "reports"

        frames.mkdir()
        reports.mkdir()

        render = frames / "render_123456"
        render.mkdir()

        config = SimpleNamespace(
            episode_id="storage_test",
            root=root,
            frames=frames,
            reports=reports,
            final_video=root / "final.mp4"
        )

        config.final_video.write_bytes(b"test_video")

        checkpoint = {
            "status": "COMPLETED"
        }

        quality = {
            "status": "PASSED",
            "summary": {"failed": 0},
            "video_sha256": "valid_hash"
        }

        production = {
            "status": "COMPLETED",
            "episode": config.episode_id,
            "video_sha256": "valid_hash"
        }

        candidates = []

        for index in range(1, 4):

            path = render / f"frame_{index:04d}.png"
            path.write_bytes(b"x" * 1024)
            candidates.append(path)

        protected = [
            render / "preview.png",
            render / "notes.txt",
            root / "character.blend",
            frames / "unrelated.png"
        ]

        for path in protected:
            path.write_bytes(b"protected")

        if mode == "incomplete":
            checkpoint["status"] = "FAILED"

        if mode == "quality_failed":
            quality["status"] = "FAILED"

        if mode == "failed_checks":
            quality["summary"]["failed"] = 1

        if mode == "hash_mismatch":
            production["video_sha256"] = "invalid"

        if mode == "missing_video":
            config.final_video.unlink()

        if mode == "wrong_episode":
            production["episode"] = "other_episode"

        write_json(
            reports / "checkpoint.json",
            checkpoint
        )

        write_json(
            reports / "quality_report.json",
            quality
        )

        write_json(
            reports / "production_report.json",
            production
        )

        recovery = (
            "render"
            if mode == "checkpoint_invalid"
            else None
        )

        decode_error = (
            RuntimeError("Decode failed")
            if mode == "decode_failed"
            else None
        )

        with patch(
            "production_storage_engine.find_recovery_stage",
            return_value=recovery
        ), patch(
            "production_storage_engine.fingerprint",
            return_value="valid_hash"
        ), patch(
            "production_storage_engine.subprocess.run",
            side_effect=decode_error
        ):

            if mode == "preview":

                result = cleanup_render_frames(
                    config, dry_run=True
                )

                assert result["candidate_files"] == 3
                assert result["deleted_files"] == 0
                assert all(p.exists() for p in candidates)

                assert not (
                    reports / "storage_cleanup_report.json"
                ).exists()

            elif mode in ("cleanup", "repeat"):

                result = cleanup_render_frames(
                    config, dry_run=False
                )

                assert result["deleted_files"] == 3
                assert result["recovered_bytes"] == 3072
                assert result["status"] == "COMPLETED"

                assert all(
                    not p.exists() for p in candidates
                )

                assert (
                    reports / "storage_cleanup_report.json"
                ).is_file()

                if mode == "repeat":

                    second = cleanup_render_frames(
                        config, dry_run=False
                    )

                    assert second["deleted_files"] == 0
                    assert second["recovered_bytes"] == 0

            else:

                blocked = False

                try:
                    cleanup_render_frames(
                        config, dry_run=False
                    )
                except RuntimeError:
                    blocked = True

                assert blocked, "Unsafe cleanup accepted"

                assert all(
                    p.exists() for p in candidates
                )

        assert all(
            p.read_bytes() == b"protected"
            for p in protected
        )

    print("TEST PASSED:", name)


tests = [
    ("Dry-run protection", "preview"),
    ("Actual PNG cleanup", "cleanup"),
    ("Repeated cleanup", "repeat"),
    ("Incomplete production protection", "incomplete"),
    ("Failed quality protection", "quality_failed"),
    ("Failed quality checks protection", "failed_checks"),
    ("Checkpoint mismatch protection", "checkpoint_invalid"),
    ("Fingerprint mismatch protection", "hash_mismatch"),
    ("Missing final video protection", "missing_video"),
    ("Wrong episode protection", "wrong_episode"),
    ("Video decoding failure protection", "decode_failed")
]

for name, mode in tests:
    run_test(name, mode)

print("\n" + "=" * 60)
print("STORAGE MANAGEMENT REGRESSION SUMMARY")
print("=" * 60)
print("TOTAL TESTS:", len(tests))
print("PASSED:", len(tests))
print("FAILED: 0")
print("REAL PRODUCTION FILES MODIFIED: 0")
print("TOONFORGE STORAGE REGRESSION SUCCESS")
