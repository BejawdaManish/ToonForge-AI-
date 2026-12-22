import json
import shutil
import unittest

from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest.mock import patch

from subtitle_execution_guard import (
    guard_subtitle_execution,
    SubtitleExecutionBlocked
)

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration,
    build_engine_fingerprints
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


ROOT = Path("outputs/subtitle_verification")
EPISODE = Path("outputs/episodes/009_repaired")


class SubtitleExecutionGuardTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.sync = json.loads(
            (ROOT / "episode_009_unified_synchronization.json")
            .read_text(encoding="utf-8-sig")
        )

        cls.before = snapshot_episode(EPISODE)

        cls.report = build_unified_subtitle_report(
            EPISODE,
            cls.sync,
            language="hi"
        )

        cls.binding = bind_subtitle_configuration(
            EPISODE,
            cls.sync,
            cls.report,
            language="hi"
        )

    @classmethod
    def tearDownClass(cls):

        if snapshot_episode(EPISODE) != cls.before:
            raise AssertionError(
                "Original production files modified"
            )

    def guard(
        self,
        episode=None,
        sync=None,
        report=None,
        binding=None,
        **kwargs
    ):

        return guard_subtitle_execution(
            EPISODE if episode is None else episode,
            self.sync if sync is None else sync,
            self.report if report is None else report,
            self.binding if binding is None else binding,
            language="hi",
            **kwargs
        )

    def temporary_episode(self):

        temp = TemporaryDirectory()

        self.addCleanup(temp.cleanup)

        episode = Path(temp.name) / EPISODE.name

        shutil.copytree(EPISODE, episode)

        return episode

    def test_valid_execution_guard(self):

        result = self.guard()

        self.assertEqual(result["status"], "PASSED")
        self.assertEqual(result["total_checks"], 7)
        self.assertEqual(result["passed_checks"], 7)
        self.assertEqual(result["failed_checks"], 0)

    def test_deterministic_guard(self):

        self.assertEqual(
            self.guard(),
            self.guard()
        )

    def test_preview_permission(self):

        self.assertTrue(
            self.guard()["preview_render_allowed"]
        )

    def test_production_permission_denied(self):

        result = self.guard()

        self.assertFalse(
            result["production_execution_allowed"]
        )

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["render_verified"])

    def test_modified_subtitle(self):

        report = deepcopy(self.report)

        report["entries"][0]["subtitle_text"] = (
            "Modified subtitle"
        )

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(report=report)

    def test_modified_segment(self):

        report = deepcopy(self.report)

        report["entries"][0]["segments"][0]["start_frame"] += 1

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(report=report)

    def test_modified_binding(self):

        binding = deepcopy(self.binding)

        binding["binding_sha256"] = "0" * 64

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(binding=binding)

    def test_modified_dependency(self):

        binding = deepcopy(self.binding)

        binding["dependencies"]["dependency_sha256"] = (
            "0" * 64
        )

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(binding=binding)

    def test_modified_synchronization(self):

        sync = deepcopy(self.sync)

        sync["execution_time"] = (
            sync.get("execution_time", 0) + 1
        )

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(sync=sync)

    def test_changed_style(self):

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(style="viral")

    def test_changed_mode(self):

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(mode="hinglish")

    def test_changed_resolution(self):

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(width=1080, height=1920)

    def test_changed_engine(self):

        engines = build_engine_fingerprints()

        engines[next(iter(engines))] = "0" * 64

        with patch(
            "subtitle_configuration_binding_engine.build_engine_fingerprints",
            return_value=engines
        ):

            with self.assertRaises(SubtitleExecutionBlocked):
                self.guard()

    def test_modified_audio(self):

        episode = self.temporary_episode()

        with (episode / "audio/line_0.wav").open("ab") as file:
            file.write(b"changed")

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(episode=episode)

    def test_missing_audio(self):

        episode = self.temporary_episode()

        (episode / "audio/line_0.wav").unlink()

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(episode=episode)

    def test_modified_conversation(self):

        episode = self.temporary_episode()

        with (episode / "audio/conversation.wav").open("ab") as file:
            file.write(b"changed")

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(episode=episode)

    def test_modified_timeline(self):

        episode = self.temporary_episode()

        path = episode / "audio/timeline.json"

        timeline = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        timeline[0]["end"] += 0.1

        path.write_text(
            json.dumps(timeline, ensure_ascii=False),
            encoding="utf-8"
        )

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(episode=episode)

    def test_modified_manifest(self):

        episode = self.temporary_episode()

        path = episode / "audio/audio_manifest.json"

        manifest = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        manifest["total_frames"] += 1

        path.write_text(
            json.dumps(manifest),
            encoding="utf-8"
        )

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(episode=episode)

    def test_report_approval_tampering(self):

        report = deepcopy(self.report)

        report["production_ready"] = True

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(report=report)

    def test_binding_approval_tampering(self):

        binding = deepcopy(self.binding)

        binding["production_ready"] = True

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(binding=binding)

    def test_render_approval_tampering(self):

        report = deepcopy(self.report)

        report["render_verified"] = True

        with self.assertRaises(SubtitleExecutionBlocked):
            self.guard(report=report)

    def test_audio_validator_failure(self):

        with patch(
            "subtitle_execution_guard.validate_audio_timeline_consistency",
            side_effect=ValueError("Audio validation failed")
        ):

            with self.assertRaisesRegex(
                SubtitleExecutionBlocked,
                "audio_consistency"
            ):
                self.guard()

    def test_invalid_validator_status(self):

        with patch(
            "subtitle_execution_guard.validate_audio_timeline_consistency",
            return_value={
                "status": "FAILED",
                "production_ready": False
            }
        ):

            with self.assertRaises(SubtitleExecutionBlocked):
                self.guard()

    def test_unexpected_validator_approval(self):

        with patch(
            "subtitle_execution_guard.validate_audio_timeline_consistency",
            return_value={
                "status": "PASSED",
                "production_ready": True
            }
        ):

            with self.assertRaises(SubtitleExecutionBlocked):
                self.guard()

    def test_semantically_invalid_rebound_report(self):

        report = deepcopy(self.report)

        report["entries"][0]["subtitle_text"] = (
            "Incorrect but newly fingerprinted subtitle"
        )

        binding = bind_subtitle_configuration(
            EPISODE,
            self.sync,
            report,
            language="hi"
        )

        with self.assertRaisesRegex(
            SubtitleExecutionBlocked,
            "unified_report_integrity"
        ):
            self.guard(
                report=report,
                binding=binding
            )

    def test_unified_integrity_failure(self):

        with patch(
            "subtitle_execution_guard.validate_unified_subtitle_report",
            side_effect=ValueError("Invalid subtitle report")
        ):

            with self.assertRaisesRegex(
                SubtitleExecutionBlocked,
                "unified_report_integrity"
            ):
                self.guard()

    def test_engine_change_during_validation(self):

        engines = build_engine_fingerprints()

        changed = deepcopy(engines)

        changed[next(iter(changed))] = "0" * 64

        with patch(
            "subtitle_execution_guard.build_engine_fingerprints",
            side_effect=[engines, changed]
        ):

            with self.assertRaisesRegex(
                SubtitleExecutionBlocked,
                "Engine files changed"
            ):
                self.guard()

    def test_final_dependency_failure(self):

        from subtitle_stale_report_validator import (
            validate_subtitle_dependencies
        )

        valid = validate_subtitle_dependencies(
            EPISODE,
            self.sync,
            self.binding["dependencies"],
            language="hi"
        )

        with patch(
            "subtitle_execution_guard.validate_subtitle_dependencies",
            side_effect=[
                valid,
                ValueError("Dependencies changed")
            ]
        ):

            with self.assertRaisesRegex(
                SubtitleExecutionBlocked,
                "final_dependency_revalidation"
            ):
                self.guard()

    def test_input_preservation(self):

        original_sync = deepcopy(self.sync)
        original_report = deepcopy(self.report)
        original_binding = deepcopy(self.binding)

        self.guard()

        self.assertEqual(self.sync, original_sync)
        self.assertEqual(self.report, original_report)
        self.assertEqual(self.binding, original_binding)

    def test_protected_production_files(self):

        self.guard()

        self.assertEqual(
            snapshot_episode(EPISODE),
            self.before
        )

    def test_guard_fingerprint(self):

        from subtitle_dependency_fingerprint_engine import (
            canonical_sha256
        )

        result = self.guard()

        payload = {
            key: value
            for key, value in result.items()
            if key != "guard_sha256"
        }

        self.assertEqual(
            canonical_sha256(payload),
            result["guard_sha256"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
