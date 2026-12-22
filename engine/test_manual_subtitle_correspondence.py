import unittest

from manual_subtitle_correspondence_engine import (
    validate_manual_word_correspondence,
    transfer_manual_word_timings
)


class ManualCorrespondenceTests(unittest.TestCase):

    def check(self, automatic, manual):

        return validate_manual_word_correspondence(
            automatic,
            manual
        )["word_correspondence_verified"]

    def test_exact_match(self):
        self.assertTrue(self.check("sir papa", "sir papa"))

    def test_capitalization(self):
        self.assertTrue(self.check("sir papa", "Sir Papa"))

    def test_punctuation(self):
        self.assertTrue(self.check("sir papa.", "Sir, papa!"))

    def test_added_word(self):
        self.assertFalse(self.check("sir papa", "sir mere papa"))

    def test_removed_word(self):
        self.assertFalse(self.check("sir mere papa", "sir papa"))

    def test_reordered_words(self):
        self.assertFalse(self.check("mere papa", "papa mere"))

    def test_replaced_word(self):
        self.assertFalse(self.check("mere papa", "mere mummy"))

    def test_spelling_change(self):
        self.assertFalse(self.check("paapa", "papa"))

    def test_numeric_change(self):
        self.assertFalse(self.check("number 100", "number 200"))

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            self.check("", "sir")

    def test_unsafe_input(self):

        with self.assertRaises(ValueError):
            self.check("sir", "{sir}")

    def test_control_character(self):

        with self.assertRaises(ValueError):
            self.check("sir", "sir\n")

    def test_verified_transfer(self):

        words = [
            {
                "word": "sir",
                "start": 0.0,
                "end": 0.5
            },
            {
                "word": "papa.",
                "start": 0.5,
                "end": 1.0
            }
        ]

        result = transfer_manual_word_timings(
            "sir papa.",
            "Sir, papa!",
            words,
            verified_timing=True
        )

        self.assertTrue(result["timing_transferred"])
        self.assertEqual(result["timed_words"][0]["word"], "Sir,")
        self.assertEqual(result["timed_words"][1]["word"], "papa!")
        self.assertEqual(result["timed_words"][0]["start"], 0.0)
        self.assertEqual(result["timed_words"][1]["end"], 1.0)
        self.assertEqual(words[0]["word"], "sir")

    def test_unverified_transfer(self):

        result = transfer_manual_word_timings(
            "sir",
            "Sir",
            [{"word": "sir"}]
        )

        self.assertFalse(result["timing_transferred"])

    def test_invalid_timed_word(self):

        result = transfer_manual_word_timings(
            "sir",
            "Sir",
            [{"word": "papa"}],
            verified_timing=True
        )

        self.assertFalse(result["timing_transferred"])

    def test_invalid_timed_count(self):

        result = transfer_manual_word_timings(
            "sir papa",
            "Sir papa",
            [{"word": "sir"}],
            verified_timing=True
        )

        self.assertFalse(result["timing_transferred"])

    def test_production_safety(self):

        result = validate_manual_word_correspondence(
            "sir",
            "Sir"
        )

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["word_highlighting_allowed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
