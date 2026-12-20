
import json
import copy
import hashlib
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import production_config
import production_checkpoint_engine as checkpoint

from production_config import ProductionConfig

from manual_story_engine import (
    load_manual_story,
    validate_manual_story,
    import_manual_story
)

from production_recovery_engine import STAGES


ROOT = Path(__file__).resolve().parents[1]

APPROVED_STORY = (
    ROOT / "scripts" / "approved" / "episode_004.json"
)

PROMPT = "A teacher and a student in a classroom"


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def snapshot(folder):

    return {
        str(path.relative_to(folder)):
            hashlib.sha256(path.read_bytes()).hexdigest()
        for path in folder.rglob("*")
        if path.is_file()
    }


class ManualStoryRegression(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.root_patch = patch.object(
            production_config,
            "ROOT",
            self.root
        )

        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

        self.config = ProductionConfig(
            episode_id="manual_regression",
            language="en"
        )

        self.config.prepare()

        self.assertTrue(
            self.config.root.resolve().is_relative_to(
                self.root.resolve()
            ),
            "Unsafe test output location"
        )

        self.story = read_json(APPROVED_STORY)

        self.source = self.root / "approved_story.json"

        self.write_story(self.story)

        self.executed = []

        self.commands = checkpoint.stage_commands(
            self.config,
            PROMPT
        )

        self.real_verify = checkpoint.verify_stage

        self.process_patch = patch.object(
            checkpoint.subprocess,
            "run",
            side_effect=self.simulate_stage
        )

        self.process = self.process_patch.start()
        self.addCleanup(self.process_patch.stop)

        self.verify_patch = patch.object(
            checkpoint,
            "verify_stage",
            side_effect=self.verify_stage
        )

        self.verify_patch.start()
        self.addCleanup(self.verify_patch.stop)


    def write_story(self, story):

        self.source.write_text(
            json.dumps(story, indent=4),
            encoding="utf-8"
        )


    def simulate_stage(self, command, **kwargs):

        matches = [
            stage
            for stage, expected in self.commands.items()
            if command == expected
        ]

        self.assertEqual(len(matches), 1)

        stage = matches[0]

        self.executed.append(stage)

        if stage == "story":

            self.config.story.write_text(
                json.dumps(self.story, indent=4),
                encoding="utf-8"
            )

        else:

            for path in checkpoint.stage_outputs(
                self.config,
                stage
            ):

                path.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                if path.name == "audio_manifest.json":

                    path.write_text(
                        json.dumps({
                            "audio_mixing": False
                        }, indent=4),
                        encoding="utf-8"
                    )

                else:

                    path.write_text(
                        f"Simulated artifact: {stage}",
                        encoding="utf-8"
                    )


    def verify_stage(self, config, stage):

        if stage == "story":

            return self.real_verify(config, stage)

        for path in checkpoint.stage_outputs(
            config,
            stage
        ):

            if not path.is_file():

                raise RuntimeError(
                    f"Missing test artifact: {path}"
                )

            if path.stat().st_size == 0:

                raise RuntimeError(
                    f"Empty test artifact: {path}"
                )


    def run_manual(self, **kwargs):

        return checkpoint.run_pipeline(
            self.config,
            prompt=PROMPT,
            story_file=self.source,
            **kwargs
        )


    def test_01_valid_story_loading(self):

        loaded = load_manual_story(
            self.source,
            "en"
        )

        self.assertEqual(loaded, self.story)

        self.assertEqual(
            len(loaded["dialogue"]),
            6
        )


    def test_02_missing_story_rejection(self):

        with self.assertRaises(FileNotFoundError):

            load_manual_story(
                self.root / "missing.json",
                "en"
            )


    def test_03_invalid_json_rejection(self):

        self.source.write_text(
            "{invalid json",
            encoding="utf-8"
        )

        with self.assertRaises(json.JSONDecodeError):

            load_manual_story(self.source, "en")


    def test_04_invalid_dialogue_count(self):

        invalid = copy.deepcopy(self.story)

        invalid["dialogue"] = invalid["dialogue"][:4]

        with self.assertRaises(ValueError):

            validate_manual_story(invalid, "en")


    def test_05_invalid_starting_speaker(self):

        invalid = copy.deepcopy(self.story)

        for line in invalid["dialogue"]:

            line["speaker"] = (
                "B" if line["speaker"] == "A" else "A"
            )

        with self.assertRaises(ValueError):

            validate_manual_story(invalid, "en")


    def test_06_short_dialogue_rejection(self):

        invalid = copy.deepcopy(self.story)

        invalid["dialogue"][0]["text"] = "Hello"

        with self.assertRaises(ValueError):

            validate_manual_story(invalid, "en")


    def test_07_long_dialogue_rejection(self):

        invalid = copy.deepcopy(self.story)

        invalid["dialogue"][0]["text"] = (
            " ".join(["word"] * 13)
        )

        with self.assertRaises(ValueError):

            validate_manual_story(invalid, "en")


    def test_08_total_word_limit(self):

        invalid = copy.deepcopy(self.story)

        for line in invalid["dialogue"]:

            line["text"] = " ".join(["word"] * 10)

        invalid["dialogue"][0]["text"] += " extra"

        with self.assertRaises(ValueError):

            validate_manual_story(invalid, "en")


    def test_09_valid_import(self):

        imported = import_manual_story(
            self.config,
            self.story
        )

        self.assertEqual(imported, self.story)

        self.assertEqual(
            read_json(self.config.story),
            self.story
        )

        self.process.assert_not_called()


    def test_10_quality_report(self):

        import_manual_story(
            self.config,
            self.story
        )

        report = read_json(
            self.config.reports /
            "story_quality_report.json"
        )

        self.assertEqual(report["mode"], "MANUAL")
        self.assertEqual(report["status"], "PASSED")

        self.assertEqual(
            report["structural_validation"],
            "PASSED"
        )

        self.assertIsNone(report["quality_score"])

        self.assertEqual(report["dialogues"], 6)

        self.assertEqual(
            report["source"],
            "User-supplied script"
        )

        self.assertEqual(
            report["title"],
            self.story["title"]
        )


    def test_11_manual_pipeline_execution(self):

        result = self.run_manual()

        self.assertEqual(
            result["status"],
            "COMPLETED"
        )

        self.assertEqual(
            result["story_mode"],
            "MANUAL"
        )

        self.assertEqual(
            self.executed,
            list(STAGES[1:])
        )

        self.assertEqual(
            result["last_execution"]["executed_stages"],
            list(STAGES)
        )

        self.assertEqual(
            result["manual_story"],
            self.story
        )


    def test_12_manual_checkpoint_persistence(self):

        self.run_manual()

        stored = checkpoint.load_checkpoint(
            self.config
        )

        self.assertEqual(
            stored["story_mode"],
            "MANUAL"
        )

        self.assertEqual(
            stored["manual_story"],
            self.story
        )

        self.assertIsNone(
            checkpoint.find_recovery_stage(
                self.config,
                stored
            )
        )


    def test_13_healthy_resume(self):

        self.run_manual()

        before = snapshot(self.config.root)

        self.process.reset_mock()

        result = checkpoint.run_pipeline(
            self.config
        )

        self.process.assert_not_called()

        self.assertEqual(
            result["status"],
            "COMPLETED"
        )

        self.assertEqual(
            snapshot(self.config.root),
            before
        )


    def test_14_identical_story_no_regeneration(self):

        self.run_manual()

        before = snapshot(self.config.root)

        self.process.reset_mock()

        self.run_manual()

        self.process.assert_not_called()

        self.assertEqual(
            snapshot(self.config.root),
            before
        )


    def test_15_modified_story_invalidation(self):

        self.run_manual()

        modified = copy.deepcopy(self.story)

        modified["title"] = "Updated Homework Story"

        self.write_story(modified)

        self.executed.clear()

        result = self.run_manual()

        self.assertEqual(
            result["last_execution"]["executed_stages"],
            list(STAGES)
        )

        self.assertEqual(
            self.executed,
            list(STAGES[1:])
        )

        self.assertEqual(
            read_json(self.config.story),
            modified
        )

        self.assertEqual(
            result["manual_story"],
            modified
        )


    def test_16_invalid_story_preserves_production(self):

        self.run_manual()

        before = snapshot(self.config.root)

        invalid = copy.deepcopy(self.story)

        invalid["dialogue"] = []

        self.write_story(invalid)

        self.process.reset_mock()

        with self.assertRaises(ValueError):

            self.run_manual()

        self.process.assert_not_called()

        self.assertEqual(
            snapshot(self.config.root),
            before
        )


    def test_17_dry_run_preservation(self):

        self.run_manual()

        before = snapshot(self.config.root)

        modified = copy.deepcopy(self.story)

        modified["title"] = "Dry Run Story"

        self.write_story(modified)

        self.process.reset_mock()

        self.run_manual(dry_run=True)

        self.process.assert_not_called()

        self.assertEqual(
            snapshot(self.config.root),
            before
        )


    def test_18_story_recovery_without_source(self):

        self.run_manual()

        self.source.unlink()

        self.config.story.unlink()

        self.executed.clear()

        result = checkpoint.run_pipeline(
            self.config
        )

        self.assertEqual(
            result["status"],
            "COMPLETED"
        )

        self.assertEqual(
            read_json(self.config.story),
            self.story
        )

        self.assertEqual(
            self.executed,
            list(STAGES[1:])
        )


    def test_19_audio_failure_and_resume(self):

        def fail_audio(command, **kwargs):

            if command == self.commands["audio"]:

                raise RuntimeError(
                    "Simulated audio failure"
                )

            return self.simulate_stage(
                command,
                **kwargs
            )

        self.process.side_effect = fail_audio

        with self.assertRaisesRegex(
            RuntimeError,
            "Simulated audio failure"
        ):

            self.run_manual()

        stored = checkpoint.load_checkpoint(
            self.config
        )

        self.assertEqual(
            stored["status"],
            "FAILED"
        )

        self.assertEqual(
            stored["stages"]["story"]["status"],
            "COMPLETED"
        )

        self.assertEqual(
            stored["stages"]["audio"]["status"],
            "FAILED"
        )

        self.assertEqual(
            stored["manual_story"],
            self.story
        )

        self.process.side_effect = self.simulate_stage

        self.executed.clear()

        result = checkpoint.run_pipeline(
            self.config
        )

        self.assertEqual(
            result["status"],
            "COMPLETED"
        )

        self.assertEqual(
            self.executed,
            list(STAGES[1:])
        )

        self.assertEqual(
            result["last_execution"]["skipped_stages"],
            ["story"]
        )


    def test_20_automatic_mode_compatibility(self):

        result = checkpoint.run_pipeline(
            self.config,
            prompt=PROMPT
        )

        self.assertEqual(
            result.get("story_mode", "AUTOMATIC"),
            "AUTOMATIC"
        )

        self.assertEqual(
            self.executed,
            list(STAGES)
        )

        self.assertEqual(
            result["status"],
            "COMPLETED"
        )


    def test_21_manual_import_requires_prompt(self):

        before = snapshot(self.config.root)

        with self.assertRaisesRegex(
            RuntimeError,
            "character prompt"
        ):

            checkpoint.run_pipeline(
                self.config,
                story_file=self.source
            )

        self.process.assert_not_called()

        self.assertEqual(
            snapshot(self.config.root),
            before
        )


    def test_22_manual_adoption_conflict(self):

        with self.assertRaisesRegex(
            RuntimeError,
            "manual import with adoption"
        ):

            self.run_manual(adopt_existing=True)

        self.process.assert_not_called()


if __name__ == "__main__":

    original_episode = (
        ROOT / "outputs" / "episodes" / "004"
    )

    before = snapshot(original_episode)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ManualStoryRegression
    )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    preserved = snapshot(original_episode) == before

    failed = len(result.failures) + len(result.errors)

    passed = (
        result.testsRun
        - failed
        - len(result.skipped)
    )

    print("\n" + "=" * 60)
    print("MANUAL STORY REGRESSION SUMMARY")
    print("=" * 60)

    print("TOTAL_TESTS:", result.testsRun)
    print("PASSED:", passed)
    print("FAILED:", failed)
    print("SKIPPED:", len(result.skipped))

    print(
        "ORIGINAL_EPISODE_PRESERVED:",
        preserved
    )

    if (
        not result.wasSuccessful()
        or not preserved
        or passed != 22
    ):

        raise SystemExit(
            "MANUAL STORY REGRESSION FAILED"
        )

    print("TOONFORGE MANUAL STORY REGRESSION SUCCESS")
