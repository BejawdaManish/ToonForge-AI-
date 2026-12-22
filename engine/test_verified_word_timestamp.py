import unittest

from copy import deepcopy

from verified_word_timestamp_engine import (
    transfer_verified_word_timestamps
)


class WordTimestampTests(unittest.TestCase):

    def setUp(self):

        self.dialogue = {
            "index": 1,
            "speaker": "B",
            "expected": "सर मेरे पापा का गुस्सा।",
            "transcribed": "सर मेरे पापा का गुस्सा",
            "status": "EXACT_MATCH",
            "exact_match": True,
            "review_required": False,
            "audio_identity_verified": True,
            "alignment_valid": True,
            "word_level_timing_eligible": True,
            "timestamp_reference": "episode_absolute",
            "audio_sha256": "a" * 64,
            "dialogue_start": 3.0,
            "dialogue_end": 5.2,
            "word_timestamps": []
        }

        words = ["सर", "मेरे", "पापा", "का", "गुस्सा"]

        for index, word in enumerate(words):

            self.dialogue["word_timestamps"].append({
                "index": index,
                "word": word,
                "start": round(3.0 + index * 0.4, 6),
                "end": round(3.4 + index * 0.4, 6),
                "probability": 0.95
            })

    def transfer(self):

        return transfer_verified_word_timestamps(
            self.dialogue
        )

    def test_successful_transfer(self):

        result = self.transfer()

        self.assertTrue(result["timing_assigned"])
        self.assertEqual(result["timed_word_count"], 5)

    def test_timestamp_preservation(self):

        result = self.transfer()

        for source, target in zip(
            self.dialogue["word_timestamps"],
            result["timed_words"]
        ):

            self.assertEqual(source["start"], target["start"])
            self.assertEqual(source["end"], target["end"])

    def test_hinglish_word(self):

        result = self.transfer()

        self.assertEqual(
            result["timed_words"][0]["subtitle_word"],
            "sir"
        )

    def test_ineligible_dialogue(self):

        self.dialogue["word_level_timing_eligible"] = False

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_review_required(self):

        self.dialogue["review_required"] = True

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_unverified_audio(self):

        self.dialogue["audio_identity_verified"] = False

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_invalid_alignment(self):

        self.dialogue["alignment_valid"] = False

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_transcription_mismatch(self):

        self.dialogue["transcribed"] = "गलत शब्द"

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_word_count_mismatch(self):

        self.dialogue["word_timestamps"].pop()

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_word_mismatch(self):

        self.dialogue["word_timestamps"][0]["word"] = "गलत"

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_word_index_mismatch(self):

        self.dialogue["word_timestamps"][0]["index"] = 99

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_invalid_timestamp_reference(self):

        self.dialogue["timestamp_reference"] = "dialogue_local"

        self.assertFalse(self.transfer()["timing_assigned"])

    def test_negative_timestamp(self):

        self.dialogue["word_timestamps"][0]["start"] = -1

        with self.assertRaises(ValueError):
            self.transfer()

    def test_overlapping_words(self):

        self.dialogue["word_timestamps"][1]["start"] = 3.2

        with self.assertRaises(ValueError):
            self.transfer()

    def test_word_outside_dialogue(self):

        self.dialogue["word_timestamps"][-1]["end"] = 9.0

        with self.assertRaises(ValueError):
            self.transfer()

    def test_invalid_probability(self):

        self.dialogue["word_timestamps"][0]["probability"] = 1.5

        with self.assertRaises(ValueError):
            self.transfer()

    def test_nonfinite_timestamp(self):

        self.dialogue["word_timestamps"][0]["end"] = float("nan")

        with self.assertRaises(ValueError):
            self.transfer()

    def test_input_preservation(self):

        original = deepcopy(self.dialogue)

        self.transfer()

        self.assertEqual(self.dialogue, original)

    def test_production_safety(self):

        self.assertFalse(self.transfer()["production_ready"])

    def test_no_fabricated_fallback_timing(self):

        self.dialogue["word_level_timing_eligible"] = False

        result = self.transfer()

        self.assertEqual(result["timed_words"], [])
        self.assertEqual(result["timed_word_count"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
