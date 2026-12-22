import json
import tempfile
import unittest

from pathlib import Path

from unified_subtitle_synchronization_engine import (
    synchronize_episode
)


class MockVerifier:

    def verify_dialogue(
        self,
        audio_path,
        expected,
        language="hi"
    ):

        review = Path(audio_path).stem == "line_1"

        detected = "गलत" if review else expected

        return {
            "expected": expected,
            "transcribed": detected,
            "duration": 1.0,
            "status": (
                "REVIEW_REQUIRED"
                if review else "EXACT_MATCH"
            ),
            "review_reasons": (
                ["Speech mismatch"] if review else []
            ),
            "word_timestamps": [
                {
                    "word": detected,
                    "start": 0.1,
                    "end": 0.8,
                    "probability": 0.95
                }
            ]
        }


class UnifiedSynchronizationTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.episode = Path(self.temp.name)
        self.audio = self.episode / "audio"
        self.audio.mkdir()

        self.timeline = [
            {
                "index": 0,
                "speaker": "A",
                "text": "नमस्ते",
                "start": 0.0,
                "end": 1.0,
                "audio": "line_0.wav"
            },
            {
                "index": 1,
                "speaker": "B",
                "text": "धन्यवाद",
                "start": 1.3,
                "end": 2.3,
                "audio": "line_1.wav"
            }
        ]

        self.manifest = {
            "duration": 2.6,
            "total_lines": 2
        }

        for index in range(2):

            (
                self.audio / f"line_{index}.wav"
            ).write_bytes(
                f"mock audio {index}".encode()
            )

        self.write_metadata()

    def tearDown(self):

        self.temp.cleanup()

    def write_metadata(self):

        (self.audio / "timeline.json").write_text(
            json.dumps(self.timeline, ensure_ascii=False),
            encoding="utf-8"
        )

        (self.audio / "audio_manifest.json").write_text(
            json.dumps(self.manifest),
            encoding="utf-8"
        )

    def synchronize(self):

        return synchronize_episode(
            self.episode,
            verifier=MockVerifier()
        )

    def test_complete_integration(self):

        result = self.synchronize()

        self.assertEqual(result["status"], "PASSED")
        self.assertEqual(result["total_dialogues"], 2)
        self.assertEqual(result["aligned_words"], 2)
        self.assertTrue(result["validation"]["valid"])

    def test_exact_dialogue_eligibility(self):

        result = self.synchronize()

        self.assertTrue(
            result["dialogues"][0][
                "word_level_timing_eligible"
            ]
        )

    def test_review_dialogue_ineligible(self):

        result = self.synchronize()

        self.assertFalse(
            result["dialogues"][1][
                "word_level_timing_eligible"
            ]
        )

    def test_timing_mode(self):

        result = self.synchronize()

        self.assertEqual(
            result["dialogues"][0]["subtitle_timing_mode"],
            "verified_word_level"
        )

        self.assertEqual(
            result["dialogues"][1]["subtitle_timing_mode"],
            "dialogue_level_review_required"
        )

    def test_absolute_timing(self):

        result = self.synchronize()

        self.assertAlmostEqual(
            result["dialogues"][1]["speech_start"],
            1.4
        )

    def test_manifest_mismatch(self):

        self.manifest["total_lines"] = 3
        self.write_metadata()

        with self.assertRaises(ValueError):
            self.synchronize()

    def test_filename_mismatch(self):

        self.timeline[0]["audio"] = "wrong.wav"
        self.write_metadata()

        with self.assertRaises(ValueError):
            self.synchronize()

    def test_invalid_sequence(self):

        self.timeline[0]["index"] = 3
        self.write_metadata()

        with self.assertRaises(ValueError):
            self.synchronize()

    def test_missing_audio(self):

        (self.audio / "line_1.wav").unlink()

        with self.assertRaises(FileNotFoundError):
            self.synchronize()

    def test_metadata_fingerprints(self):

        result = self.synchronize()

        self.assertEqual(
            len(result["timeline_sha256"]), 64
        )

        self.assertEqual(
            len(result["manifest_sha256"]), 64
        )

    def test_audio_preservation(self):

        result = self.synchronize()

        self.assertTrue(result["audio_files_preserved"])

        self.assertEqual(
            result["protected_audio_files"], 4
        )

    def test_production_safety(self):

        result = self.synchronize()

        self.assertFalse(result["production_ready"])

    def test_summary_counts(self):

        result = self.synchronize()

        self.assertEqual(
            result["word_level_eligible_dialogues"], 1
        )

        self.assertEqual(
            result["review_required_dialogues"], 1
        )

    def test_unsupported_language(self):

        with self.assertRaises(ValueError):

            synchronize_episode(
                self.episode,
                language="invalid",
                verifier=MockVerifier()
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
