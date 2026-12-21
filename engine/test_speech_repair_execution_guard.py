import copy
import json
import tempfile
import unittest

from pathlib import Path
from types import SimpleNamespace

from speech_repair_execution_guard import (
    file_hash,
    protected_fingerprints,
    validate_repair_guard,
    validate_repair_plan
)


class RepairGuardTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        root = Path(self.temp.name)

        self.config = SimpleNamespace(
            root=root,
            episode_id="test_repair",
            language="hi",
            voice_backend="indic-parler",
            story=root / "story.json",
            audio=root / "audio",
            reports=root / "reports"
        )

        self.config.audio.mkdir()
        self.config.reports.mkdir()

        self.config.story.write_text(
            '{"dialogue": []}',
            encoding="utf-8"
        )

        self.audio = self.config.audio / "line_0.wav"

        self.audio.write_bytes(b"approved audio")

        self.marker = (
            self.config.reports /
            "repair_preparation_report.json"
        )

        self.marker.write_text(
            json.dumps({
                "status": "PASSED",
                "repair_episode": "test_repair"
            }),
            encoding="utf-8"
        )

        self.checkpoint = {
            "prompt": "Original prompt",
            "story_mode": "MANUAL",
            "manual_story": {"dialogue": []},
            "stages": {
                "story": {
                    "status": "COMPLETED",
                    "fingerprints": {
                        "story.json": file_hash(
                            self.config.story
                        )
                    }
                },
                "audio": {
                    "status": "COMPLETED",
                    "fingerprints": {
                        "audio/line_0.wav": file_hash(
                            self.audio
                        )
                    }
                }
            }
        }

        self.checkpoint["repair_protection"] = {
            "report_sha256": file_hash(self.marker),
            "prompt": self.checkpoint["prompt"],
            "manual_story": copy.deepcopy(
                self.checkpoint["manual_story"]
            ),
            "stages": {
                stage: copy.deepcopy(
                    self.checkpoint["stages"][stage]["fingerprints"]
                )
                for stage in ("story", "audio")
            },
            "files": protected_fingerprints(self.config)
        }

    def validate(self, **kwargs):

        return validate_repair_guard(
            self.config,
            self.checkpoint,
            **kwargs
        )

    def test_valid_repair(self):
        self.assertTrue(self.validate())

    def test_cast_resume(self):
        self.assertTrue(
            self.validate(from_stage="cast")
        )

    def test_animation_resume(self):
        self.assertTrue(
            self.validate(from_stage="animation")
        )

    def test_story_regeneration_blocked(self):
        with self.assertRaises(RuntimeError):
            self.validate(from_stage="story")

    def test_audio_regeneration_blocked(self):
        with self.assertRaises(RuntimeError):
            self.validate(from_stage="audio")

    def test_prompt_change_blocked(self):
        with self.assertRaises(RuntimeError):
            self.validate(prompt="Changed prompt")

    def test_story_import_blocked(self):
        with self.assertRaises(RuntimeError):
            self.validate(story_file="new.json")

    def test_adoption_blocked(self):
        with self.assertRaises(RuntimeError):
            self.validate(adopt_existing=True)

    def test_physical_audio_corruption(self):

        self.audio.write_bytes(b"corrupted audio")

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_physical_story_corruption(self):

        self.config.story.write_text(
            "modified story",
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_missing_audio_file(self):

        self.audio.unlink()

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_unexpected_audio_file(self):

        (
            self.config.audio / "unexpected.wav"
        ).write_bytes(b"unexpected")

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_modified_report(self):

        self.marker.write_text(
            '{"status":"FAILED"}',
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_missing_report(self):

        self.marker.unlink()

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_missing_protection_metadata(self):

        self.checkpoint.pop("repair_protection")

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_modified_checkpoint_fingerprints(self):

        self.checkpoint["stages"]["audio"][
            "fingerprints"
        ] = {}

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_invalid_audio_status(self):

        self.checkpoint["stages"]["audio"][
            "status"
        ] = "PENDING"

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_invalid_story_status(self):

        self.checkpoint["stages"]["story"][
            "status"
        ] = "FAILED"

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_modified_manual_story(self):

        self.checkpoint["manual_story"] = {
            "dialogue": ["changed"]
        }

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_wrong_language(self):

        self.config.language = "en"

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_wrong_voice_backend(self):

        self.config.voice_backend = "piper"

        with self.assertRaises(RuntimeError):
            self.validate()

    def test_safe_execution_plan(self):

        validate_repair_plan(
            True,
            ["cast", "animation", "render"]
        )

    def test_unsafe_story_plan(self):

        with self.assertRaises(RuntimeError):
            validate_repair_plan(
                True, ["story", "audio", "cast"]
            )

    def test_unsafe_audio_plan(self):

        with self.assertRaises(RuntimeError):
            validate_repair_plan(
                True, ["audio", "cast"]
            )

    def test_normal_episode_unaffected(self):

        self.marker.unlink()

        self.checkpoint.pop("repair_protection")

        self.assertFalse(self.validate())

        validate_repair_plan(
            False, ["story", "audio", "cast"]
        )


if __name__ == "__main__":
    unittest.main()
