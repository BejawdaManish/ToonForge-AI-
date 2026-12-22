import json
import unittest

from pathlib import Path
from copy import deepcopy

from subtitle_synchronization_validator import (
    validate_synchronization
)


class SynchronizationIntegrityTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.audio = Path(
            "outputs/episodes/009_repaired/audio"
        )

        cls.original = json.loads(
            Path(
                "outputs/subtitle_verification/"
                "episode_009_repaired_alignment.json"
            ).read_text(encoding="utf-8-sig")
        )

        cls.timeline = json.loads(
            (cls.audio / "timeline.json").read_text(
                encoding="utf-8-sig"
            )
        )

    def setUp(self):

        self.report = deepcopy(self.original)

    def validate(self):

        return validate_synchronization(
            self.report,
            self.timeline,
            self.audio
        )

    def test_valid_episode(self):

        result = self.validate()

        self.assertTrue(result["valid"])
        self.assertEqual(result["total_dialogues"], 6)
        self.assertEqual(result["validated_words"], 37)
        self.assertEqual(result["verified_audio"], 6)

    def test_review_preservation(self):

        result = self.validate()

        self.assertEqual(result["exact_matches"], 1)
        self.assertEqual(result["review_required"], 5)
        self.assertFalse(result["all_dialogues_exact"])

    def test_stale_audio_fingerprint(self):

        self.report["dialogues"][0]["audio_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            self.validate()

    def test_unverified_audio(self):

        self.report["dialogues"][0]["audio_identity_verified"] = False

        with self.assertRaises(ValueError):
            self.validate()

    def test_incorrect_dialogue_count(self):

        self.report["total_dialogues"] = 10

        with self.assertRaises(ValueError):
            self.validate()

    def test_incorrect_word_count(self):

        self.report["aligned_words"] = 100

        with self.assertRaises(ValueError):
            self.validate()

    def test_dialogue_index_mismatch(self):

        self.report["dialogues"][0]["index"] = 99

        with self.assertRaises(ValueError):
            self.validate()

    def test_speaker_mismatch(self):

        self.report["dialogues"][0]["speaker"] = "Wrong"

        with self.assertRaises(ValueError):
            self.validate()

    def test_dialogue_text_mismatch(self):

        self.report["dialogues"][0]["expected"] = "Wrong"

        with self.assertRaises(ValueError):
            self.validate()

    def test_dialogue_start_corruption(self):

        self.report["dialogues"][1]["dialogue_start"] += 0.5

        with self.assertRaises(ValueError):
            self.validate()

    def test_dialogue_end_corruption(self):

        self.report["dialogues"][1]["dialogue_end"] += 0.5

        with self.assertRaises(ValueError):
            self.validate()

    def test_absolute_word_corruption(self):

        self.report["dialogues"][1]["word_timestamps"][0]["end"] += 0.1

        with self.assertRaises(ValueError):
            self.validate()

    def test_local_word_corruption(self):

        self.report["dialogues"][1]["word_timestamps"][0]["local_end"] += 0.1

        with self.assertRaises(ValueError):
            self.validate()

    def test_negative_word_timestamp(self):

        self.report["dialogues"][0]["word_timestamps"][0]["start"] = -1

        with self.assertRaises(ValueError):
            self.validate()

    def test_nonfinite_timestamp(self):

        self.report["dialogues"][0]["word_timestamps"][0]["end"] = float("nan")

        with self.assertRaises(ValueError):
            self.validate()

    def test_word_index_corruption(self):

        self.report["dialogues"][1]["word_timestamps"][0]["index"] = 99

        with self.assertRaises(ValueError):
            self.validate()

    def test_false_approval(self):

        self.report["dialogues"][0]["exact_match"] = True
        self.report["dialogues"][0]["review_required"] = False

        with self.assertRaises(ValueError):
            self.validate()

    def test_speech_boundary_corruption(self):

        self.report["dialogues"][1]["speech_end"] += 0.5

        with self.assertRaises(ValueError):
            self.validate()

    def test_production_safety(self):

        result = self.validate()

        self.assertFalse(result["production_ready"])

    def test_input_preservation(self):

        original = deepcopy(self.report)

        self.validate()

        self.assertEqual(self.report, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
