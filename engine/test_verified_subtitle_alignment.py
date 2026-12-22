import unittest

from copy import deepcopy

from verified_subtitle_alignment_engine import (
    align_verified_dialogue,
    align_episode_dialogues,
)


class VerifiedSubtitleAlignmentTests(unittest.TestCase):

    def setUp(self):

        self.verified = {
            "index": 1,
            "speaker": "B",
            "expected": "सर मेरे पापा का गुस्सा।",
            "duration": 2.1827,
            "exact_match": True,
            "review_required": False,
            "timestamp_reference": "dialogue_local",
            "audio_identity_verified": False,
            "production_ready": False,
            "word_timestamps": [
                {
                    "index": i,
                    "word": word,
                    "start": i * 0.4,
                    "end": (i + 1) * 0.4,
                    "probability": 0.85,
                }
                for i, word in enumerate(
                    ["सर", "मेरे", "पापा", "का", "गुस्सा"]
                )
            ],
        }

        self.timeline = {
            "index": 1,
            "speaker": "B",
            "text": self.verified["expected"],
            "start": 3.0284,
            "end": 5.2111,
        }

    def align(self):

        return align_verified_dialogue(
            self.verified,
            self.timeline
        )

    def test_absolute_timestamp_conversion(self):

        result = self.align()

        self.assertAlmostEqual(
            result["speech_start"], 3.0284
        )

        self.assertAlmostEqual(
            result["speech_end"], 5.0284
        )

    def test_local_timestamp_preservation(self):

        result = self.align()

        self.assertAlmostEqual(
            result["word_timestamps"][0]["local_start"],
            0.0
        )

        self.assertAlmostEqual(
            result["word_timestamps"][-1]["local_end"],
            2.0
        )

    def test_word_count_preservation(self):

        result = self.align()

        self.assertEqual(
            len(result["word_timestamps"]), 5
        )

    def test_timestamp_reference(self):

        result = self.align()

        self.assertEqual(
            result["timestamp_reference"],
            "episode_absolute"
        )

    def test_index_mismatch(self):

        self.timeline["index"] = 2

        with self.assertRaises(ValueError):
            self.align()

    def test_speaker_mismatch(self):

        self.timeline["speaker"] = "A"

        with self.assertRaises(ValueError):
            self.align()

    def test_text_mismatch(self):

        self.timeline["text"] = "Different dialogue"

        with self.assertRaises(ValueError):
            self.align()

    def test_duration_mismatch(self):

        self.timeline["end"] += 1

        with self.assertRaises(ValueError):
            self.align()

    def test_negative_start(self):

        self.timeline["start"] = -1

        with self.assertRaises(ValueError):
            self.align()

    def test_invalid_boundary(self):

        self.timeline["end"] = self.timeline["start"]

        with self.assertRaises(ValueError):
            self.align()

    def test_nonfinite_timestamp(self):

        self.timeline["start"] = float("nan")

        with self.assertRaises(ValueError):
            self.align()

    def test_overlapping_words(self):

        self.verified["word_timestamps"][1]["start"] = 0.1

        with self.assertRaises(ValueError):
            self.align()

    def test_word_outside_dialogue(self):

        self.verified["word_timestamps"][-1]["end"] = 5

        with self.assertRaises(ValueError):
            self.align()

    def test_double_alignment_rejection(self):

        result = self.align()

        with self.assertRaises(ValueError):

            align_verified_dialogue(
                result,
                self.timeline
            )

    def test_review_status_preservation(self):

        self.verified["exact_match"] = False
        self.verified["review_required"] = True

        result = self.align()

        self.assertTrue(result["review_required"])
        self.assertFalse(result["exact_match"])

    def test_no_speech_alignment(self):

        self.verified["word_timestamps"] = []
        self.verified["exact_match"] = False
        self.verified["review_required"] = True

        result = self.align()

        self.assertIsNone(result["speech_start"])
        self.assertIsNone(result["speech_end"])

    def test_production_safety(self):

        result = self.align()

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["audio_identity_verified"])

    def test_input_preservation(self):

        original = deepcopy(self.verified)

        self.align()

        self.assertEqual(
            self.verified,
            original
        )

    def test_episode_alignment(self):

        result = align_episode_dialogues(
            {"dialogues": [self.verified]},
            [self.timeline],
            16.3
        )

        self.assertEqual(result["aligned_dialogues"], 1)
        self.assertEqual(result["aligned_words"], 5)

    def test_episode_duration_violation(self):

        with self.assertRaises(ValueError):

            align_episode_dialogues(
                {"dialogues": [self.verified]},
                [self.timeline],
                4.0
            )

    def test_episode_overlap(self):

        second = deepcopy(self.verified)
        second["index"] = 2

        second_timeline = deepcopy(self.timeline)
        second_timeline["index"] = 2
        second_timeline["start"] += 1
        second_timeline["end"] += 1

        with self.assertRaises(ValueError):

            align_episode_dialogues(
                {"dialogues": [self.verified, second]},
                [self.timeline, second_timeline],
                16.3
            )

    def test_reconstructed_timeline_shift(self):

        original = self.align()

        self.timeline["start"] += 0.4992
        self.timeline["end"] += 0.4992

        shifted = self.align()

        for old, new in zip(
            original["word_timestamps"],
            shifted["word_timestamps"]
        ):

            self.assertAlmostEqual(
                new["start"] - old["start"],
                0.4992
            )

            self.assertAlmostEqual(
                new["end"] - old["end"],
                0.4992
            )

        print("TIMELINE SHIFT: 0.4992 seconds")
        print("WORD SYNCHRONIZATION: PASSED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
