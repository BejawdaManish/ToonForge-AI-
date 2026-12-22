import unittest

from copy import deepcopy

from subtitle_two_line_layout_engine import (
    build_two_line_layout,
    apply_two_line_layout
)


class TwoLineLayoutTests(unittest.TestCase):

    def setUp(self):

        self.entry = {
            "subtitle": "Mera project complete hai.",
            "start": 0.0,
            "end": 3.0,
            "word_level_enabled": False,
            "timestamp_reference": "episode_absolute",
            "review_required": True,
            "timed_words": []
        }

    def test_single_line(self):

        result = build_two_line_layout("Hello world")

        self.assertEqual(result["line_count"], 1)

    def test_two_lines(self):

        result = build_two_line_layout(
            "Hello world again",
            max_chars_per_line=12
        )

        self.assertEqual(result["line_count"], 2)
        self.assertTrue(result["layout_valid"])

    def test_balanced_lines(self):

        result = build_two_line_layout(
            "aaaa bbbb cccc dddd",
            max_chars_per_line=14
        )

        self.assertEqual(
            result["lines"],
            ["aaaa bbbb", "cccc dddd"]
        )

    def test_balance_difference(self):

        result = build_two_line_layout(
            "aaaa bbbb cccc dddd",
            max_chars_per_line=14
        )

        self.assertEqual(result["balance_difference"], 0)

    def test_punctuation_boundary(self):

        result = build_two_line_layout(
            "Hello there, how are you?",
            max_chars_per_line=16
        )

        self.assertEqual(
            result["lines"],
            ["Hello there,", "how are you?"]
        )

    def test_connector_boundary(self):

        result = build_two_line_layout(
            "project ready lekin testing pending",
            max_chars_per_line=23
        )

        self.assertEqual(
            result["lines"],
            ["project ready", "lekin testing pending"]
        )

    def test_dependent_word_preservation(self):

        result = build_two_line_layout(
            "mera project ka result ready hai",
            max_chars_per_line=20
        )

        self.assertEqual(
            result["lines"],
            ["mera project ka result", "ready hai"]
        ) if len("mera project ka result") <= 20 else self.assertFalse(
            result["lines"][1].startswith("ka ")
        )

    def test_line_width(self):

        result = build_two_line_layout(
            "Hello world again",
            max_chars_per_line=12
        )

        for line in result["lines"]:

            self.assertLessEqual(len(line), 12)

    def test_formatted_text(self):

        result = build_two_line_layout(
            "aaaa bbbb cccc dddd",
            max_chars_per_line=14
        )

        self.assertEqual(
            result["formatted_text"],
            "aaaa bbbb\ncccc dddd"
        )

    def test_text_preservation(self):

        text = "Mera project complete hai."

        result = build_two_line_layout(
            text,
            max_chars_per_line=18
        )

        self.assertEqual(
            " ".join(result["lines"]),
            text
        )

    def test_english_preservation(self):

        text = "Python 3.12 aur OpenAI API"

        result = build_two_line_layout(
            text,
            max_chars_per_line=18
        )

        self.assertEqual(
            " ".join(result["lines"]),
            text
        )

    def test_whitespace_normalization(self):

        result = build_two_line_layout(
            "Hello    world"
        )

        self.assertEqual(
            result["normalized_text"],
            "Hello world"
        )

    def test_exact_width(self):

        result = build_two_line_layout(
            "a" * 34
        )

        self.assertEqual(result["line_count"], 1)
        self.assertTrue(result["layout_valid"])

    def test_oversized_word(self):

        result = build_two_line_layout(
            "Extraordinary",
            max_chars_per_line=5
        )

        self.assertFalse(result["layout_valid"])
        self.assertTrue(result["review_required"])

    def test_impossible_layout(self):

        result = build_two_line_layout(
            "one two three four five six",
            max_chars_per_line=6
        )

        self.assertFalse(result["layout_valid"])

    def test_invalid_layout_text_preserved(self):

        text = "one two three four five six"

        result = build_two_line_layout(
            text,
            max_chars_per_line=6
        )

        self.assertEqual(
            " ".join(result["lines"]),
            text
        )

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            build_two_line_layout("")

    def test_invalid_input(self):

        with self.assertRaises(ValueError):
            build_two_line_layout(None)

    def test_invalid_width(self):

        with self.assertRaises(ValueError):
            build_two_line_layout(
                "Hello",
                max_chars_per_line=0
            )

    def test_deterministic_output(self):

        text = "Mera project complete hai."

        self.assertEqual(
            build_two_line_layout(text),
            build_two_line_layout(text)
        )

    def test_integrated_layout(self):

        result = apply_two_line_layout(self.entry)

        self.assertTrue(result["layout_valid"])
        self.assertTrue(result["text_preserved"])

    def test_integrated_two_lines(self):

        result = apply_two_line_layout(
            self.entry,
            max_chars_per_line=18
        )

        self.assertEqual(
            result["two_line_segments"],
            1
        )

    def test_integrated_single_line(self):

        result = apply_two_line_layout(self.entry)

        self.assertEqual(
            result["single_line_segments"],
            1
        )

    def test_integrated_invalid_layout(self):

        result = apply_two_line_layout(
            self.entry,
            max_chars_per_line=3
        )

        self.assertFalse(result["layout_valid"])
        self.assertGreater(result["invalid_layouts"], 0)

    def test_review_preservation(self):

        result = apply_two_line_layout(self.entry)

        self.assertTrue(result["review_required"])

    def test_input_preservation(self):

        original = deepcopy(self.entry)

        apply_two_line_layout(self.entry)

        self.assertEqual(self.entry, original)

    def test_no_timing_modification(self):

        result = apply_two_line_layout(self.entry)

        self.assertFalse(result["timing_modified"])
        self.assertFalse(result["timing_assigned"])

    def test_production_safety(self):

        result = apply_two_line_layout(self.entry)

        self.assertFalse(result["production_ready"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
