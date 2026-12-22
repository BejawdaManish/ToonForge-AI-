import json
import shutil
import unittest

from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory

from subtitle_stale_report_validator import (
    validate_subtitle_dependencies,
    StaleSubtitleReportError
)

from subtitle_dependency_fingerprint_engine import (
    canonical_sha256
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


ROOT = Path("outputs/subtitle_verification")
EPISODE = Path("outputs/episodes/009_repaired")


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


class StaleReportTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.sync = read_json(
            ROOT / "episode_009_unified_synchronization.json"
        )

        cls.saved = read_json(
            ROOT / "episode_009_subtitle_dependencies.json"
        )

        cls.before = snapshot_episode(EPISODE)

    def setUp(self):

        self.temp = TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.episode = Path(
            self.temp.name
        ) / EPISODE.name

        self.episode.mkdir()

        shutil.copy2(
            EPISODE / "story.json",
            self.episode / "story.json"
        )

        shutil.copytree(
            EPISODE / "audio",
            self.episode / "audio"
        )

    @classmethod
    def tearDownClass(cls):

        if snapshot_episode(EPISODE) != cls.before:
            raise AssertionError(
                "Original production files modified"
            )

    def validate(self, saved=None, sync=None, **kwargs):

        return validate_subtitle_dependencies(
            self.episode,
            self.sync if sync is None else sync,
            self.saved if saved is None else saved,
            language="hi",
            **kwargs
        )

    def test_valid_dependencies(self):

        result = self.validate()

        self.assertTrue(result["valid"])
        self.assertFalse(result["stale_report"])
        self.assertEqual(
            result["validated_dependencies"], 19
        )

    def test_deterministic_validation(self):

        self.assertEqual(
            self.validate(),
            self.validate()
        )

    def test_modified_story(self):

        path = self.episode / "story.json"

        story = read_json(path)

        story["dialogue"][0]["subtitle_text"] = (
            "Modified manual subtitle"
        )

        path.write_text(
            json.dumps(story, ensure_ascii=False),
            encoding="utf-8"
        )

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_modified_line_audio(self):

        path = self.episode / "audio/line_0.wav"

        with path.open("ab") as file:
            file.write(b"changed")

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_modified_conversation(self):

        path = self.episode / "audio/conversation.wav"

        with path.open("ab") as file:
            file.write(b"changed")

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_modified_mixed_audio(self):

        path = self.episode / "audio/conversation_mixed.wav"

        with path.open("ab") as file:
            file.write(b"changed")

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_modified_timeline(self):

        path = self.episode / "audio/timeline.json"

        timeline = read_json(path)

        timeline[0]["end"] += 0.01

        path.write_text(
            json.dumps(timeline, ensure_ascii=False),
            encoding="utf-8"
        )

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_modified_manifest(self):

        path = self.episode / "audio/audio_manifest.json"

        manifest = read_json(path)

        manifest["total_frames"] += 1

        path.write_text(
            json.dumps(manifest),
            encoding="utf-8"
        )

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_added_dependency(self):

        path = self.episode / "audio/extra.json"

        path.write_text("{}", encoding="utf-8")

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_removed_dependency(self):

        path = self.episode / "audio/line_0.json"

        path.unlink()

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_missing_audio(self):

        path = self.episode / "audio/line_0.wav"

        path.unlink()

        with self.assertRaises(StaleSubtitleReportError):
            self.validate()

    def test_style_change(self):

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(style="viral")

    def test_mode_change(self):

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(mode="hinglish")

    def test_resolution_change(self):

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(width=1080, height=1920)

    def test_synchronization_change(self):

        sync = deepcopy(self.sync)

        sync["execution_time"] = (
            sync.get("execution_time", 0) + 1
        )

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(sync=sync)

    def test_fingerprint_tampering(self):

        saved = deepcopy(self.saved)

        saved["dependency_sha256"] = "0" * 64

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(saved=saved)

    def test_file_hash_tampering(self):

        saved = deepcopy(self.saved)

        saved["file_fingerprints"]["story.json"] = (
            "0" * 64
        )

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(saved=saved)

    def test_recomputed_fingerprint_tampering(self):

        saved = deepcopy(self.saved)

        saved["file_fingerprints"]["story.json"] = (
            "0" * 64
        )

        payload = {
            key: value
            for key, value in saved.items()
            if key not in (
                "dependency_sha256",
                "production_ready",
                "status"
            )
        }

        saved["dependency_sha256"] = canonical_sha256(
            payload
        )

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(saved=saved)

    def test_schema_change(self):

        saved = deepcopy(self.saved)

        saved["schema_version"] = "999"

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(saved=saved)

    def test_production_approval(self):

        saved = deepcopy(self.saved)

        saved["production_ready"] = True

        with self.assertRaises(StaleSubtitleReportError):
            self.validate(saved=saved)

    def test_input_preservation(self):

        original_saved = deepcopy(self.saved)
        original_sync = deepcopy(self.sync)

        before = snapshot_episode(self.episode)

        self.validate()

        self.assertEqual(self.saved, original_saved)
        self.assertEqual(self.sync, original_sync)

        self.assertEqual(
            snapshot_episode(self.episode),
            before
        )

    def test_production_safety(self):

        result = self.validate()

        self.assertFalse(result["production_ready"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
