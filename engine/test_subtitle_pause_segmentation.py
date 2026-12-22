import unittest

from copy import deepcopy

from subtitle_pause_segmentation_engine import (
    segment_with_speech_pauses
)


class PauseSegmentationTests(unittest.TestCase):

    def setUp(self):

        self.entry = {
            "subtitle": "sir mera project complete hai.",
            "start": 0.0,
            "end": 3.0,
            "word_level_enabled": True,
            "timestamp_reference": "episode_absolute",
            "review_required": False,
            "timed_words": []
        }

        words = [
            "sir", "mera", "project",
            "complete", "hai."
        ]

        intervals = [
            (0.0, 0.3),
            (0.9, 1.2),
            (1.2, 1.6),
            (1.9, 2.3),
            (2.3, 2.7)
        ]

        for index, (word, interval) in enumerate(
            zip(words, intervals)
        ):

            self.entry["timed_words"].append({
                "index": index,
                "subtitle_word": word,
                "start": interval[0],
                "end": interval[1]
            })

    def run_engine(self, **kwargs):

        return segment_with_speech_pauses(
            self.entry,
            **kwargs
        )

    def test_pause_detection(self):

        self.assertEqual(
            self.run_engine()["total_pauses"], 2
        )

    def test_strong_pause_detection(self):

        self.assertEqual(
            self.run_engine()["strong_pauses"], 1
        )

    def test_pause_duration(self):

        pause = self.run_engine()["detected_pauses"][0]

        self.assertEqual(pause["duration"], 0.6)

    def test_normal_pause(self):

        pause = self.run_engine()["detected_pauses"][1]

        self.assertEqual(pause["strength"], "normal")

    def test_pause_boundary(self):

        pause = self.run_engine()["detected_pauses"][0]

        self.assertEqual(pause["boundary"], 1)

    def test_strong_pause_segmentation(self):

        segment = self.run_engine()["segments"][0]

        self.assertEqual(segment["text"], "sir")
        self.assertTrue(segment["pause_boundary"])

    def test_pause_aware_mode(self):

        self.assertTrue(
            self.run_engine()["pause_aware"]
        )

    def test_text_preservation(self):

        result = self.run_engine()

        self.assertEqual(
            " ".join(
                segment["text"]
                for segment in result["segments"]
            ),
            self.entry["subtitle"]
        )

    def test_word_count(self):

        result = self.run_engine()

        self.assertEqual(
            sum(
                segment["word_count"]
                for segment in result["segments"]
            ),
            5
        )

    def test_custom_pause_threshold(self):

        result = self.run_engine(
            minimum_pause=0.4
        )

        self.assertEqual(result["total_pauses"], 1)

    def test_no_detected_pauses(self):

        result = self.run_engine(
            minimum_pause=0.7,
            strong_pause=1.0
        )

        self.assertEqual(result["total_pauses"], 0)

    def test_invalid_threshold(self):

        with self.assertRaises(ValueError):
            self.run_engine(minimum_pause=0)

    def test_invalid_threshold_order(self):

        with self.assertRaises(ValueError):

            self.run_engine(
                minimum_pause=0.8,
                strong_pause=0.5
            )

    def test_unverified_fallback(self):

        self.entry["word_level_enabled"] = False

        result = self.run_engine()

        self.assertFalse(result["pause_aware"])
        self.assertTrue(result["review_required"])
        self.assertEqual(result["total_pauses"], 0)

    def test_word_count_mismatch(self):

        self.entry["timed_words"].pop()

        self.assertFalse(
            self.run_engine()["pause_aware"]
        )

    def test_word_text_mismatch(self):

        self.entry["timed_words"][0]["subtitle_word"] = "wrong"

        self.assertFalse(
            self.run_engine()["pause_aware"]
        )

    def test_invalid_word_index(self):

        self.entry["timed_words"][0]["index"] = 99

        with self.assertRaises(ValueError):
            self.run_engine()

    def test_overlapping_words(self):

        self.entry["timed_words"][1]["start"] = 0.1

        with self.assertRaises(ValueError):
            self.run_engine()

    def test_invalid_word_duration(self):

        self.entry["timed_words"][0]["end"] = 0

        with self.assertRaises(ValueError):
            self.run_engine()

    def test_word_outside_dialogue(self):

        self.entry["timed_words"][-1]["end"] = 5

        with self.assertRaises(ValueError):
            self.run_engine()

    def test_nonfinite_timestamp(self):

        self.entry["timed_words"][0]["start"] = float("nan")

        with self.assertRaises(ValueError):
            self.run_engine()

    def test_invalid_timestamp_reference(self):

        self.entry["timestamp_reference"] = "dialogue_local"

        with self.assertRaises(ValueError):
            self.run_engine()

    def test_layout_preservation(self):

        result = self.run_engine(
            max_chars_per_line=10
        )

        for segment in result["segments"]:

            for line in segment["estimated_lines"]:

                self.assertLessEqual(len(line), 10)

    def test_review_preservation(self):

        self.entry["review_required"] = True

        self.assertTrue(
            self.run_engine()["review_required"]
        )

    def test_input_preservation(self):

        original = deepcopy(self.entry)

        self.run_engine()

        self.assertEqual(self.entry, original)

    def test_no_fabricated_segment_timing(self):

        result = self.run_engine()

        self.assertFalse(result["timing_assigned"])

        for segment in result["segments"]:

            self.assertNotIn("start", segment)
            self.assertNotIn("end", segment)

    def test_production_safety(self):

        self.assertFalse(
            self.run_engine()["production_ready"]
        )

    def test_deterministic_output(self):

        self.assertEqual(
            self.run_engine(),
            self.run_engine()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
