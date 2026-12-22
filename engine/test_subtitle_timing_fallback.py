import unittest

from copy import deepcopy

from subtitle_timing_fallback_engine import (
    resolve_subtitle_timing
)


class SubtitleFallbackTests(unittest.TestCase):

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

    def resolve(self):

        return resolve_subtitle_timing(
            self.dialogue
        )

    def test_verified_word_level(self):

        result = self.resolve()

        self.assertTrue(result["word_level_enabled"])
        self.assertEqual(result["timed_word_count"], 5)

    def test_review_fallback(self):

        self.dialogue["word_level_timing_eligible"] = False

        result = self.resolve()

        self.assertFalse(result["word_level_enabled"])
        self.assertTrue(result["dialogue_level_enabled"])
        self.assertTrue(result["review_required"])

    def test_fallback_boundaries(self):

        self.dialogue["word_level_timing_eligible"] = False

        result = self.resolve()

        self.assertEqual(result["start"], 3.0)
        self.assertEqual(result["end"], 5.2)

    def test_fallback_duration(self):

        self.dialogue["word_level_timing_eligible"] = False

        self.assertEqual(self.resolve()["duration"], 2.2)

    def test_no_fabricated_words(self):

        self.dialogue["word_level_timing_eligible"] = False

        result = self.resolve()

        self.assertEqual(result["timed_words"], [])
        self.assertEqual(result["timed_word_count"], 0)

    def test_complex_token_fallback(self):

        self.dialogue["expected"] = "Python 3.12"

        result = self.resolve()

        self.assertFalse(result["word_level_enabled"])
        self.assertEqual(result["subtitle"], "Python 3.12")

    def test_currency_fallback(self):

        self.dialogue["expected"] = "मेरे पास ₹500 हैं।"

        result = self.resolve()

        self.assertFalse(result["word_level_enabled"])
        self.assertTrue(result["review_required"])

    def test_punctuation_fallback(self):

        self.dialogue["expected"] = "सर , क्या हुआ ?"

        self.assertFalse(
            self.resolve()["word_level_enabled"]
        )

    def test_transcription_mismatch(self):

        self.dialogue["transcribed"] = "गलत शब्द"

        self.assertFalse(
            self.resolve()["word_level_enabled"]
        )

    def test_missing_word_fallback(self):

        self.dialogue["word_timestamps"].pop()

        self.assertFalse(
            self.resolve()["word_level_enabled"]
        )

    def test_invalid_start(self):

        self.dialogue["dialogue_start"] = -1

        with self.assertRaises(ValueError):
            self.resolve()

    def test_invalid_end(self):

        self.dialogue["dialogue_end"] = 2.0

        with self.assertRaises(ValueError):
            self.resolve()

    def test_nonfinite_boundary(self):

        self.dialogue["dialogue_end"] = float("nan")

        with self.assertRaises(ValueError):
            self.resolve()

    def test_unverified_audio_rejection(self):

        self.dialogue["audio_identity_verified"] = False

        with self.assertRaises(ValueError):
            self.resolve()

    def test_invalid_alignment_rejection(self):

        self.dialogue["alignment_valid"] = False

        with self.assertRaises(ValueError):
            self.resolve()

    def test_invalid_timestamp_reference(self):

        self.dialogue["timestamp_reference"] = "dialogue_local"

        with self.assertRaises(ValueError):
            self.resolve()

    def test_corrupted_word_timing(self):

        self.dialogue["word_timestamps"][0]["end"] = 20.0

        with self.assertRaises(ValueError):
            self.resolve()

    def test_fallback_reason(self):

        self.dialogue["word_level_timing_eligible"] = False

        self.assertEqual(
            self.resolve()["fallback_reason"],
            "Speech verification requires review"
        )

    def test_fingerprint_preservation(self):

        self.assertEqual(
            self.resolve()["audio_sha256"],
            self.dialogue["audio_sha256"]
        )

    def test_input_preservation(self):

        original = deepcopy(self.dialogue)

        self.resolve()

        self.assertEqual(self.dialogue, original)

    def test_production_safety(self):

        self.assertFalse(
            self.resolve()["production_ready"]
        )

    def test_deterministic_output(self):

        self.assertEqual(
            self.resolve(),
            self.resolve()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
