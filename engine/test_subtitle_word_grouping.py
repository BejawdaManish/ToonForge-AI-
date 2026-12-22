import unittest

from subtitle_word_grouping_engine import (
    build_subtitle_word_groups
)


class SubtitleWordGroupingTests(unittest.TestCase):

    def test_basic_hindi(self):

        result = build_subtitle_word_groups(
            "सर मेरे पापा का गुस्सा।"
        )

        self.assertTrue(result["grouping_valid"])
        self.assertEqual(result["total_groups"], 5)
        self.assertEqual(result["source_token_count"], 5)

    def test_decimal_number(self):

        result = build_subtitle_word_groups(
            "Python 3.12 सीखना है।"
        )

        self.assertTrue(result["grouping_valid"])

        group = result["groups"][1]

        self.assertEqual(group["subtitle"], "3.12")
        self.assertEqual(group["source_tokens"], ["3", "12"])
        self.assertEqual(group["speech_indices"], [1, 2])

    def test_currency_expansion(self):

        result = build_subtitle_word_groups(
            "मेरे पास ₹500 हैं।"
        )

        self.assertTrue(result["grouping_valid"])

        group = result["groups"][2]

        self.assertEqual(group["group_type"], "one_to_many")
        self.assertEqual(group["source_token_count"], 1)
        self.assertTrue(result["review_required"])

    def test_hyphenated_word(self):

        result = build_subtitle_word_groups(
            "AI-powered system"
        )

        self.assertTrue(result["grouping_valid"])

        group = result["groups"][0]

        self.assertEqual(group["subtitle"], "AI-powered")
        self.assertEqual(group["speech_indices"], [0, 1])

    def test_technical_token(self):

        result = build_subtitle_word_groups(
            "GPT-4 और Python"
        )

        self.assertTrue(result["grouping_valid"])

        self.assertEqual(
            result["groups"][0]["subtitle"],
            "GPT-4"
        )

    def test_standalone_punctuation(self):

        result = build_subtitle_word_groups(
            "सर , क्या हुआ ?"
        )

        self.assertTrue(result["grouping_valid"])

        group = result["groups"][1]

        self.assertEqual(
            group["group_type"],
            "punctuation_only"
        )

        self.assertEqual(group["speech_indices"], [])

    def test_attached_punctuation(self):

        result = build_subtitle_word_groups(
            "सर, क्या हुआ?"
        )

        self.assertTrue(result["grouping_valid"])
        self.assertEqual(result["source_token_count"], 3)

    def test_repeated_words(self):

        result = build_subtitle_word_groups(
            "नहीं नहीं नहीं"
        )

        self.assertEqual(
            [
                group["speech_indices"]
                for group in result["groups"]
            ],
            [[0], [1], [2]]
        )

    def test_english_case_preservation(self):

        result = build_subtitle_word_groups(
            "Python OpenAI API"
        )

        self.assertEqual(
            result["subtitle"],
            "Python OpenAI API"
        )

    def test_compound_indices(self):

        result = build_subtitle_word_groups(
            "Python 3.12 project"
        )

        self.assertEqual(
            result["groups"][2]["speech_indices"],
            [3]
        )

    def test_reconstruction(self):

        result = build_subtitle_word_groups(
            "मेरा AI-powered project है।"
        )

        reconstructed = " ".join(
            group["subtitle"]
            for group in result["groups"]
        )

        self.assertEqual(
            reconstructed,
            result["subtitle"]
        )

    def test_multiple_spaces(self):

        result = build_subtitle_word_groups(
            "सर    मेरे   पापा"
        )

        self.assertTrue(result["grouping_valid"])
        self.assertEqual(result["total_groups"], 3)

    def test_only_punctuation(self):

        result = build_subtitle_word_groups("...")

        self.assertFalse(result["grouping_valid"])

    def test_complex_review_preservation(self):

        result = build_subtitle_word_groups(
            "Python 3.12"
        )

        self.assertTrue(result["review_required"])

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            build_subtitle_word_groups("")

    def test_invalid_input(self):

        with self.assertRaises(ValueError):
            build_subtitle_word_groups(None)

    def test_no_fabricated_timing(self):

        result = build_subtitle_word_groups(
            "Python 3.12 सीखना है।"
        )

        self.assertFalse(result["timing_assigned"])

        for group in result["groups"]:

            self.assertNotIn("start", group)
            self.assertNotIn("end", group)

    def test_production_safety(self):

        result = build_subtitle_word_groups(
            "सर मेरे पापा का गुस्सा।"
        )

        self.assertFalse(result["production_ready"])

    def test_deterministic_output(self):

        text = "Python 3.12 और ₹500"

        self.assertEqual(
            build_subtitle_word_groups(text),
            build_subtitle_word_groups(text)
        )

    def test_stress(self):

        text = "सर Python 3.12"

        for _ in range(100):

            result = build_subtitle_word_groups(text)

            self.assertTrue(result["grouping_valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
