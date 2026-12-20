import json
import tempfile
import subprocess

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from production_storage_engine import cleanup_render_frames


def run_test(mode):

    with tempfile.TemporaryDirectory() as temp:

        root = Path(temp)
        frames = root / "frames"
        reports = root / "reports"
        outside = root / "protected"

        for folder in (frames, reports, outside):
            folder.mkdir()

        render = frames / "render_123456"
        render.mkdir()

        config = SimpleNamespace(
            episode_id="storage_safety_test",
            root=root,
            frames=frames,
            reports=reports,
            final_video=root / "final.mp4"
        )

        config.final_video.write_bytes(b"video")

        documents = {
            "checkpoint.json": {
                "status": "COMPLETED"
            },
            "quality_report.json": {
                "status": "PASSED",
                "summary": {"failed": 0},
                "video_sha256": "valid_hash"
            },
            "production_report.json": {
                "status": "COMPLETED",
                "episode": config.episode_id,
                "video_sha256": "valid_hash"
            }
        }

        for name, data in documents.items():
            (reports / name).write_text(
                json.dumps(data),
                encoding="utf-8"
            )

        candidates = []

        for index in range(1, 4):
            path = render / f"frame_{index:04d}.png"
            path.write_bytes(b"x" * 1024)
            candidates.append(path)

        protected = outside / "frame_9999.png"
        protected.write_bytes(b"protected")

        with patch(
            "production_storage_engine.find_recovery_stage",
            return_value=None
        ), patch(
            "production_storage_engine.fingerprint",
            return_value="valid_hash"
        ), patch(
            "production_storage_engine.subprocess.run"
        ) as mocked_run:

            if mode == "junction":

                junction = frames / "render_999999"

                mocked_run.stop if False else None

                with patch.stopall if False else open(
                    root / "junction_test.log", "w"
                ) as log:

                    pass

                # Use a real Windows junction.
                from os import system

                result = system(
                    f'cmd /c mklink /J "{junction}" "{outside}"'
                )

                assert result == 0, "Junction creation failed"

                try:
                    try:
                        cleanup_render_frames(
                            config, dry_run=False
                        )
                    except RuntimeError as error:
                        assert "Unsafe" in str(error)
                    else:
                        raise AssertionError(
                            "Junction cleanup was accepted"
                        )

                    assert all(
                        p.exists() for p in candidates
                    )

                finally:
                    junction.rmdir()

            elif mode == "interrupted":

                original_unlink = Path.unlink

                def interrupted_unlink(path, *args, **kwargs):

                    if path == candidates[1]:
                        raise PermissionError(
                            "Simulated locked frame"
                        )

                    return original_unlink(
                        path, *args, **kwargs
                    )

                with patch.object(
                    Path,
                    "unlink",
                    interrupted_unlink
                ):

                    try:
                        cleanup_render_frames(
                            config, dry_run=False
                        )
                    except PermissionError:
                        pass
                    else:
                        raise AssertionError(
                            "Expected cleanup failure"
                        )

                report = json.loads(
                    (
                        reports /
                        "storage_cleanup_report.json"
                    ).read_text(encoding="utf-8")
                )

                assert report["status"] == "FAILED"
                assert report["deleted_files"] == 1
                assert report["recovered_bytes"] == 1024

                assert not candidates[0].exists()
                assert candidates[1].exists()
                assert candidates[2].exists()

                retry = cleanup_render_frames(
                    config, dry_run=False
                )

                assert retry["status"] == "COMPLETED"
                assert retry["deleted_files"] == 2

            elif mode == "unrelated":

                other = frames / "manual_preview"
                other.mkdir()

                extra = other / "frame_0001.png"
                extra.write_bytes(b"manual_preview")

                nested = render / "nested"
                nested.mkdir()

                nested_file = nested / "frame_0001.png"
                nested_file.write_bytes(b"nested_preview")

                result = cleanup_render_frames(
                    config, dry_run=False
                )

                assert result["deleted_files"] == 3

                assert extra.read_bytes() == b"manual_preview"
                assert nested_file.read_bytes() == b"nested_preview"

        assert protected.read_bytes() == b"protected"

    print("TEST PASSED:", mode)


for mode in ("junction", "interrupted", "unrelated"):
    run_test(mode)

print("=" * 60)
print("EXTENDED STORAGE SAFETY SUMMARY")
print("TOTAL TESTS: 3")
print("PASSED: 3")
print("FAILED: 0")
print("REAL PRODUCTION FILES MODIFIED: 0")
print("EXTENDED STORAGE SAFETY SUCCESS")
