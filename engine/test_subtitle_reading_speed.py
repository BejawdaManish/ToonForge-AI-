import unittest

from copy import deepcopy

from subtitle_reading_speed_engine import (
    optimize_subtitle_reading_speed
)


class ReadingSpeedOptimizationTests(unittest.TestCase):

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

        intervals = [
            (0.0, 0.3),
            (0.9, 1.2),
            (1.2, 1.6),
            (1.9, 2.3),
            (2.3, 2.7)
        ]

        for index, (word, interval) in enumerate(
            zip(self.entry["subtitle"].split(), intervals)
        ):

            self.entry["timed_words"].append({
                "index": index,
                "subtitle_word": word,
                "start": interval[0],
                "end": interval[1]
            })

    def optimize(self, **kwargs):

        return optimize_subtitle_reading_speed(
            self.entry,
            **kwargs
        )

    def test_basic_optimization(self):

        result = self.optimize()

        self.assertTrue(result["text_preserved"])
        self.assertGreater(
            result["optimized_segment_count"], 0
        )

    def test_verified_timing(self):

        self.assertTrue(
            self.optimize()["verified_word_timing"]
        )

    def test_text_preservation(self):

        result = self.optimize()

        self.assertEqual(
            " ".join(
                item["text"]
                for item in result["segments"]
            ),
            self.entry["subtitle"]
        )

    def test_word_count_preservation(self):

        result = self.optimize()

        self.assertEqual(
            sum(
                item["word_count"]
                for item in result["segments"]
            ),
            5
        )

    def test_strong_pause_preservation(self):

        result = self.optimize()

        self.assertEqual(
            result["segments"][0]["end_word_exclusive"],
            1
        )

    def test_strong_pause_metadata(self):

        self.assertEqual(
            self.optimize()["strong_pause_boundaries"],
            [1]
        )

    def test_verified_duration(self):

        first = self.optimize()["segments"][0]

        self.assertEqual(
            first["available_duration"], 0.3
        )

    def test_verified_cps(self):

        first = self.optimize()["segments"][0]

        self.assertEqual(
            first["characters_per_second"], 10.0
        )

    def test_verified_timing_basis(self):

        first = self.optimize()["segments"][0]

        self.assertEqual(
            first["timing_basis"],
            "verified_speech_window"
        )

    def test_comfortable_segment(self):

        first = self.optimize()["segments"][0]

        self.assertEqual(
            first["reading_speed"], "COMFORTABLE"
        )

    def test_excessive_speed(self):

        result = self.optimize(
            target_cps=4,
            maximum_cps=5
        )

        self.assertGreater(
            result["excessive_segments"], 0
        )

        self.assertTrue(result["review_required"])

    def test_fast_speed(self):

        result = self.optimize(
            target_cps=8,
            maximum_cps=30
        )

        self.assertGreater(
            result["fast_segments"], 0
        )

    def test_merge_improves_reading_speed(self):

        self.entry["subtitle"] = "Hello, world."

        self.entry["timed_words"] = [
            {
                "index": 0,
                "subtitle_word": "Hello,",
                "start": 0.0,
                "end": 0.2
            },
            {
                "index": 1,
                "subtitle_word": "world.",
                "start": 0.5,
                "end": 1.5
            }
        ]

        result = self.optimize()

        self.assertEqual(
            result["original_segment_count"], 2
        )

        self.assertEqual(
            result["optimized_segment_count"], 1
        )

        self.assertEqual(
            result["merged_segments"], 1
        )

        self.assertEqual(
            result["segments"][0]["text"],
            "Hello, world."
        )

    def test_no_merge_across_strong_pause(self):

        result = self.optimize(
            target_cps=5,
            maximum_cps=20
        )

        self.assertEqual(
            result["segments"][0]["text"], "sir"
        )

    def test_fallback_single_segment(self):

        self.entry["word_level_enabled"] = False

        result = self.optimize()

        self.assertFalse(
            result["verified_word_timing"]
        )

        self.assertEqual(
            result["segments"][0]["timing_basis"],
            "dialogue_window"
        )

    def test_fallback_multiple_segments(self):

        self.entry["word_level_enabled"] = False

        result = self.optimize(
            max_chars_per_line=8
        )

        self.assertGreater(
            result["unknown_speed_segments"], 0
        )

        for segment in result["segments"]:

            self.assertIsNone(
                segment["characters_per_second"]
            )

            self.assertIsNone(
                segment["available_duration"]
            )

    def test_no_fabricated_segment_timing(self):

        result = self.optimize()

        for segment in result["segments"]:

            self.assertNotIn("start", segment)
            self.assertNotIn("end", segment)

            self.assertFalse(
                segment["timing_assigned"]
            )

    def test_layout_constraints(self):

        result = self.optimize(
            max_chars_per_line=10
        )

        for segment in result["segments"]:

            for line in segment["estimated_lines"]:

                self.assertLessEqual(len(line), 10)

    def test_oversized_word(self):

        result = self.optimize(
            max_chars_per_line=3
        )

        self.assertGreater(
            result["invalid_layouts"], 0
        )

        self.assertTrue(result["review_required"])

    def test_invalid_duration(self):

        self.entry["end"] = 0

        with self.assertRaises(ValueError):
            self.optimize()

    def test_negative_start(self):

        self.entry["start"] = -1

        with self.assertRaises(ValueError):
            self.optimize()

    def test_nonfinite_duration(self):

        self.entry["end"] = float("nan")

        with self.assertRaises(ValueError):
            self.optimize()

    def test_invalid_speed_limits(self):

        with self.assertRaises(ValueError):

            self.optimize(
                target_cps=25,
                maximum_cps=20
            )

    def test_review_preservation(self):

        self.entry["review_required"] = True

        self.assertTrue(
            self.optimize()["review_required"]
        )

    def test_input_preservation(self):

        original = deepcopy(self.entry)

        self.optimize()

        self.assertEqual(self.entry, original)

    def test_no_timing_modification(self):

        result = self.optimize()

        self.assertFalse(result["timing_modified"])
        self.assertFalse(result["timing_assigned"])

    def test_production_safety(self):

        self.assertFalse(
            self.optimize()["production_ready"]
        )

    def test_deterministic_output(self):

        self.assertEqual(
            self.optimize(),
            self.optimize()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
