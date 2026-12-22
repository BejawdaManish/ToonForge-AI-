import unittest
from copy import deepcopy

from verified_dialogue_extraction_engine import (
    extract_verified_dialogue,
    extract_episode_dialogues,
)


class VerifiedDialogueTests(unittest.TestCase):

    def setUp(self):

        self.dialogue = {
            "index": 1,
            "speaker": "B",
            "text": "सर मेरे पापा का गुस्सा।",
        }

        words = ["सर", "मेरे", "पापा", "का", "गुस्सा"]

        self.record = {
            "index": 1,
            "speaker": "B",
            "expected": self.dialogue["text"],
            "transcribed": " ".join(words),
            "duration": 2.1827,
            "status": "EXACT_MATCH",
            "review_reasons": [],
            "word_timestamps": [
                {
                    "word": word,
                    "start": i * 0.4,
                    "end": (i + 1) * 0.4,
                    "probability": 0.85,
                }
                for i, word in enumerate(words)
            ],
        }

    def extract(self):

        return extract_verified_dialogue(
            self.record,
            self.dialogue
        )

    def test_exact_match(self):

        result = self.extract()

        self.assertTrue(result["exact_match"])
        self.assertFalse(result["review_required"])
        self.assertEqual(result["word_count"], 5)

    def test_review_required(self):

        self.record["status"] = "REVIEW_REQUIRED"

        result = self.extract()

        self.assertFalse(result["exact_match"])
        self.assertTrue(result["review_required"])

    def test_index_mismatch(self):

        self.record["index"] = 5

        with self.assertRaises(ValueError):
            self.extract()

    def test_speaker_mismatch(self):

        self.record["speaker"] = "A"

        with self.assertRaises(ValueError):
            self.extract()

    def test_dialogue_mismatch(self):

        self.record["expected"] = "Different dialogue"

        with self.assertRaises(ValueError):
            self.extract()

    def test_negative_timestamp(self):

        self.record["word_timestamps"][0]["start"] = -1

        with self.assertRaises(ValueError):
            self.extract()

    def test_overlapping_timestamps(self):

        self.record["word_timestamps"][1]["start"] = 0.1

        with self.assertRaises(ValueError):
            self.extract()

    def test_timestamp_outside_audio(self):

        self.record["word_timestamps"][-1]["end"] = 10

        with self.assertRaises(ValueError):
            self.extract()

    def test_invalid_probability(self):

        self.record["word_timestamps"][0]["probability"] = 1.5

        with self.assertRaises(ValueError):
            self.extract()

    def test_nonfinite_timestamp(self):

        self.record["word_timestamps"][0]["start"] = float("nan")

        with self.assertRaises(ValueError):
            self.extract()

    def test_timestamp_transcription_mismatch(self):

        self.record["word_timestamps"][0]["word"] = "Wrong"

        with self.assertRaises(ValueError):
            self.extract()

    def test_false_exact_match(self):

        self.record["transcribed"] = "सर मेरे पापा"

        with self.assertRaises(ValueError):
            self.extract()

    def test_local_timestamp_reference(self):

        result = self.extract()

        self.assertEqual(
            result["timestamp_reference"],
            "dialogue_local"
        )

        self.assertAlmostEqual(result["speech_start"], 0.0)
        self.assertAlmostEqual(result["speech_end"], 2.0)

    def test_episode_extraction(self):

        result = extract_episode_dialogues(
            {"dialogues": [self.record]},
            [self.dialogue]
        )

        self.assertEqual(result["total_dialogues"], 1)
        self.assertEqual(result["exact_matches"], 1)

    def test_duplicate_index(self):

        with self.assertRaises(ValueError):

            extract_episode_dialogues(
                {
                    "dialogues": [
                        self.record,
                        deepcopy(self.record)
                    ]
                },
                [self.dialogue, deepcopy(self.dialogue)]
            )

    def test_missing_record(self):

        with self.assertRaises(ValueError):

            extract_episode_dialogues(
                {"dialogues": []},
                [self.dialogue]
            )

    def test_production_safety(self):

        result = self.extract()

        self.assertFalse(result["audio_identity_verified"])
        self.assertFalse(result["production_ready"])

    def test_input_preservation(self):

        original = deepcopy(self.record)

        self.extract()

        self.assertEqual(self.record, original)

    def test_no_speech(self):

        self.record["status"] = "NO_SPEECH_DETECTED"
        self.record["transcribed"] = ""
        self.record["word_timestamps"] = []

        result = self.extract()

        self.assertTrue(result["review_required"])
        self.assertEqual(result["word_count"], 0)
        self.assertIsNone(result["speech_start"])

    def test_replacement_without_index(self):

        del self.record["index"]
        del self.record["speaker"]

        result = self.extract()

        self.assertEqual(result["index"], 1)
        self.assertEqual(result["speaker"], "B")
        self.assertTrue(result["exact_match"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
