import unittest

from subtitle_readability_engine import (
    analyze_subtitle_readability
)


class SubtitleReadabilityTests(unittest.TestCase):

    def test_basic_subtitle(self):

        result = analyze_subtitle_readability(
            "sir mere paapa ka gussa.",
            2.182667
        )

        self.assertEqual(result["word_count"], 5)
        self.assertTrue(result["layout_valid"])

    def test_character_count(self):

        result = analyze_subtitle_readability(
            "Hello world", 2
        )

        self.assertEqual(result["character_count"], 11)

    def test_characters_per_second(self):

        result = analyze_subtitle_readability(
            "Hello world", 2
        )

        self.assertEqual(
            result["characters_per_second"], 5.5
        )

    def test_words_per_minute(self):

        result = analyze_subtitle_readability(
            "Hello world", 2
        )

        self.assertEqual(result["words_per_minute"], 60)

    def test_comfortable_speed(self):

        result = analyze_subtitle_readability(
            "Hello world", 2
        )

        self.assertEqual(
            result["reading_speed"], "COMFORTABLE"
        )

    def test_fast_speed(self):

        result = analyze_subtitle_readability(
            "a" * 18, 1
        )

        self.assertEqual(result["reading_speed"], "FAST")
        self.assertTrue(result["review_required"])

    def test_excessive_speed(self):

        result = analyze_subtitle_readability(
            "Hello world", 0.5
        )

        self.assertEqual(
            result["reading_speed"], "EXCESSIVE"
        )

        self.assertFalse(result["reading_speed_valid"])

    def test_target_boundary(self):

        result = analyze_subtitle_readability(
            "a" * 17, 1
        )

        self.assertEqual(
            result["reading_speed"], "COMFORTABLE"
        )

    def test_maximum_boundary(self):

        result = analyze_subtitle_readability(
            "a" * 20, 1
        )

        self.assertTrue(result["reading_speed_valid"])

    def test_whitespace_normalization(self):

        result = analyze_subtitle_readability(
            "Hello    world", 2
        )

        self.assertEqual(
            result["normalized_text"], "Hello world"
        )

    def test_two_line_layout(self):

        result = analyze_subtitle_readability(
            "Hello world",
            2,
            max_chars_per_line=6
        )

        self.assertEqual(
            result["estimated_lines"],
            ["Hello", "world"]
        )

        self.assertTrue(result["layout_valid"])

    def test_segmentation_required(self):

        result = analyze_subtitle_readability(
            "Hello world again",
            3,
            max_chars_per_line=6
        )

        self.assertTrue(result["segmentation_required"])
        self.assertFalse(result["layout_valid"])

    def test_oversized_word(self):

        result = analyze_subtitle_readability(
            "Extraordinary",
            2,
            max_chars_per_line=5
        )

        self.assertEqual(
            result["oversized_words"],
            ["Extraordinary"]
        )

        self.assertFalse(result["layout_valid"])

    def test_punctuation_boundaries(self):

        result = analyze_subtitle_readability(
            "Hello, how are you?", 3
        )

        self.assertEqual(
            result["punctuation_boundaries"],
            [0, 3]
        )

    def test_minimum_duration(self):

        result = analyze_subtitle_readability(
            "a" * 20, 2
        )

        self.assertEqual(
            result["minimum_reading_duration"], 1.0
        )

    def test_recommended_duration(self):

        result = analyze_subtitle_readability(
            "a" * 17, 2
        )

        self.assertEqual(
            result["recommended_reading_duration"], 1.0
        )

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability("", 2)

    def test_invalid_input(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability(None, 2)

    def test_zero_duration(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability("Hello", 0)

    def test_negative_duration(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability("Hello", -1)

    def test_nonfinite_duration(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability(
                "Hello", float("nan")
            )

    def test_invalid_line_width(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability(
                "Hello", 2, max_chars_per_line=0
            )

    def test_invalid_line_count(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability(
                "Hello", 2, max_lines=0
            )

    def test_invalid_speed_limits(self):

        with self.assertRaises(ValueError):
            analyze_subtitle_readability(
                "Hello", 2,
                target_cps=25,
                maximum_cps=20
            )

    def test_no_timing_modification(self):

        result = analyze_subtitle_readability(
            "Hello world", 2
        )

        self.assertFalse(result["timing_modified"])
        self.assertEqual(result["duration"], 2)

    def test_production_safety(self):

        result = analyze_subtitle_readability(
            "Hello world", 2
        )

        self.assertFalse(result["production_ready"])

    def test_deterministic_output(self):

        self.assertEqual(
            analyze_subtitle_readability("Hello", 2),
            analyze_subtitle_readability("Hello", 2)
        )

    def test_text_preservation(self):

        text = "Python 3.12 aur OpenAI API"

        result = analyze_subtitle_readability(text, 4)

        self.assertEqual(
            " ".join(result["estimated_lines"]),
            text
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
