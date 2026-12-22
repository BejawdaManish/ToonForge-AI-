import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from unittest.mock import patch

import production_config

from production_config import ProductionConfig

from production_checkpoint_engine import (
    STAGES,
    stage_outputs,
    stage_fingerprints,
    load_checkpoint,
    save_checkpoint,
    find_recovery_stage,
    stage_commands
)

from production_recovery_engine import verify_stage

from unified_presentation_timing_engine import (
    snapshot_episode
)


class CheckpointCompatibilityTests(unittest.TestCase):

    def setUp(self):

        self.workspace = TemporaryDirectory()

        self.addCleanup(self.workspace.cleanup)

        root_patch = patch.object(
            production_config,
            "ROOT",
            Path(self.workspace.name)
        )

        root_patch.start()

        self.addCleanup(root_patch.stop)

        self.config = ProductionConfig(
            episode_id="checkpoint_fixture",
            language="en"
        )

        self.config.prepare()

        self.story = {
            "title": "Checkpoint Test",
            "environment": "classroom",
            "dialogue": [{
                "speaker": "A",
                "text": "Hello everyone",
                "emotion": "neutral"
            }]
        }

        self.report = {
            "episode": self.config.episode_id,
            "language": "en",
            "summary": {
                "subtitles": 1,
                "frames": 90,
                "fps": 30,
                "resolution": [720, 1280],
                "duration": 3.0,
                "failed": 0
            },
            "entries": [{
                "index": 1,
                "speaker": "A",
                "text": "Hello everyone",
                "subtitle_text": "Hello everyone",
                "start": 0.1,
                "end": 2.5,
                "duration": 2.4
            }]
        }

        self.write_json(
            self.config.story,
            self.story
        )

        self.write_json(
            self.config.audio / "audio_manifest.json",
            {"total_frames": 90}
        )

        self.report_path = (
            self.config.reports / "subtitle_report.json"
        )

        self.write_json(
            self.report_path,
            self.report
        )

        self.srt = (
            self.config.subtitles / "conversation.srt"
        )

        self.srt.write_text(
            "1\n00:00:00,100 --> 00:00:02,500\nHello everyone\n",
            encoding="utf-8"
        )

        self.video = (
            self.config.renders / "subtitled_video.mp4"
        )

        self.video.write_bytes(
            b"synthetic-checkpoint-video"
        )

    def write_json(self, path, data):

        path.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

    def test_subtitle_artifact_contract(self):

        self.assertEqual(
            stage_outputs(self.config, "subtitle"),
            [self.srt, self.video, self.report_path]
        )

    def test_subtitle_command_preserved(self):

        command = stage_commands(
            self.config,
            "Test prompt"
        )["subtitle"]

        self.assertTrue(
            any(
                item.endswith("production_subtitle_engine.py")
                for item in command
            )
        )

    def test_legacy_recovery_validation(self):

        verify_stage(self.config, "subtitle")

    def test_three_artifact_fingerprints(self):

        hashes = stage_fingerprints(
            self.config,
            "subtitle"
        )

        self.assertEqual(len(hashes), 3)

        for value in hashes.values():

            self.assertEqual(len(value), 64)

    def test_fingerprint_determinism(self):

        self.assertEqual(
            stage_fingerprints(self.config, "subtitle"),
            stage_fingerprints(self.config, "subtitle")
        )

    def test_modified_srt_detected(self):

        before = stage_fingerprints(
            self.config, "subtitle"
        )

        self.srt.write_text(
            "Modified subtitle",
            encoding="utf-8"
        )

        self.assertNotEqual(
            before,
            stage_fingerprints(self.config, "subtitle")
        )

    def test_modified_video_detected(self):

        before = stage_fingerprints(
            self.config, "subtitle"
        )

        self.video.write_bytes(b"modified-video")

        self.assertNotEqual(
            before,
            stage_fingerprints(self.config, "subtitle")
        )

    def test_modified_report_detected(self):

        before = stage_fingerprints(
            self.config, "subtitle"
        )

        self.report["entries"][0]["subtitle_text"] = "Invalid"

        self.write_json(self.report_path, self.report)

        self.assertNotEqual(
            before,
            stage_fingerprints(self.config, "subtitle")
        )

        with self.assertRaises(RuntimeError):

            verify_stage(self.config, "subtitle")

    def test_missing_srt_rejected(self):

        self.srt.unlink()

        with self.assertRaises(RuntimeError):

            verify_stage(self.config, "subtitle")

    def test_missing_video_rejected(self):

        self.video.unlink()

        with self.assertRaises(RuntimeError):

            verify_stage(self.config, "subtitle")

    def test_wrong_frame_count_rejected(self):

        self.report["summary"]["frames"] = 999

        self.write_json(self.report_path, self.report)

        with self.assertRaises(RuntimeError):

            verify_stage(self.config, "subtitle")

    def test_wrong_resolution_rejected(self):

        self.report["summary"]["resolution"] = [1920, 1080]

        self.write_json(self.report_path, self.report)

        with self.assertRaises(RuntimeError):

            verify_stage(self.config, "subtitle")

    def test_checkpoint_roundtrip(self):

        checkpoint = load_checkpoint(self.config)

        checkpoint["stages"]["subtitle"] = {
            "status": "COMPLETED",
            "fingerprints": stage_fingerprints(
                self.config, "subtitle"
            )
        }

        save_checkpoint(self.config, checkpoint)

        self.assertEqual(
            load_checkpoint(self.config),
            checkpoint
        )

    def test_pending_subtitle_recovery(self):

        checkpoint = load_checkpoint(self.config)

        for stage in STAGES:

            checkpoint["stages"][stage] = {
                "status": "COMPLETED",
                "fingerprints": {}
            }

        checkpoint["stages"]["subtitle"]["status"] = "PENDING"

        with patch(
            "production_checkpoint_engine.verify_stage"
        ), patch(
            "production_checkpoint_engine.stage_fingerprints",
            return_value={}
        ):

            self.assertEqual(
                find_recovery_stage(
                    self.config,
                    checkpoint
                ),
                "subtitle"
            )

    def test_modified_subtitle_recovery(self):

        checkpoint = load_checkpoint(self.config)

        original_hashes = stage_fingerprints(
            self.config, "subtitle"
        )

        for stage in STAGES:

            checkpoint["stages"][stage] = {
                "status": "COMPLETED",
                "fingerprints": (
                    original_hashes
                    if stage == "subtitle"
                    else {}
                )
            }

        self.srt.write_text(
            "Changed subtitle",
            encoding="utf-8"
        )

        actual_hashes = stage_fingerprints(
            self.config, "subtitle"
        )

        def fingerprints(config, stage):

            return (
                actual_hashes
                if stage == "subtitle"
                else {}
            )

        with patch(
            "production_checkpoint_engine.verify_stage"
        ), patch(
            "production_checkpoint_engine.stage_fingerprints",
            side_effect=fingerprints
        ):

            self.assertEqual(
                find_recovery_stage(
                    self.config,
                    checkpoint
                ),
                "subtitle"
            )

    def test_recovery_validation_read_only(self):

        before = snapshot_episode(self.config.root)

        verify_stage(self.config, "subtitle")

        stage_fingerprints(self.config, "subtitle")

        self.assertEqual(
            snapshot_episode(self.config.root),
            before
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        CheckpointCompatibilityTests
    )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    if not result.wasSuccessful():

        raise SystemExit(1)

    print("=" * 65)
    print("CHECKPOINT COMPATIBILITY SUMMARY")
    print("=" * 65)
    print("TOTAL_TESTS:", result.testsRun)
    print("PASSED:", result.testsRun)
    print("FAILED: 0")
    print("LEGACY_ARTIFACT_CONTRACT: PRESERVED")
    print("FINGERPRINT_VALIDATION: PASSED")
    print("RECOVERY_STAGE_SELECTION: PASSED")
    print("ISOLATED_FIXTURE: True")
    print("PRODUCTION_READY: False")
    print("CHECKPOINT COMPATIBILITY SUCCESS")
