import unittest

from hinglish_word_mapping_engine import (
    build_hinglish_word_mapping
)


class HinglishWordMappingTests(unittest.TestCase):

    def test_basic_mapping(self):

        result = build_hinglish_word_mapping(
            "सर मेरे पापा का गुस्सा।"
        )

        self.assertTrue(result["mapping_valid"])
        self.assertEqual(result["mapped_words"], 5)

    def test_word_order(self):

        result = build_hinglish_word_mapping(
            "मैं आज कॉलेज आया।"
        )

        self.assertEqual(
            [word["source"] for word in result["mappings"]],
            ["मैं", "आज", "कॉलेज", "आया।"]
        )

    def test_repeated_words(self):

        result = build_hinglish_word_mapping(
            "नहीं नहीं नहीं"
        )

        self.assertEqual(result["mapped_words"], 3)

        self.assertEqual(
            [word["index"] for word in result["mappings"]],
            [0, 1, 2]
        )

    def test_english_preservation(self):

        result = build_hinglish_word_mapping(
            "मेरा Python project है।"
        )

        self.assertTrue(result["mapping_valid"])

        self.assertEqual(
            result["mappings"][1]["subtitle"],
            "Python"
        )

        self.assertEqual(
            result["mappings"][2]["subtitle"],
            "project"
        )

    def test_pure_english(self):

        result = build_hinglish_word_mapping(
            "Hello my friend."
        )

        self.assertTrue(result["mapping_valid"])

        self.assertEqual(
            result["subtitle"],
            "Hello my friend."
        )

    def test_punctuation(self):

        result = build_hinglish_word_mapping(
            "सर, क्या हुआ?"
        )

        self.assertTrue(result["mapping_valid"])

        self.assertTrue(
            result["subtitle"].endswith("?")
        )

    def test_hindi_full_stop(self):

        result = build_hinglish_word_mapping(
            "सर।"
        )

        self.assertEqual(result["subtitle"], "sir.")

    def test_numbers(self):

        result = build_hinglish_word_mapping(
            "मेरे पास 100 रुपये हैं।"
        )

        self.assertTrue(result["mapping_valid"])

        self.assertEqual(
            result["mappings"][2]["subtitle"],
            "100"
        )

    def test_multiple_spaces(self):

        result = build_hinglish_word_mapping(
            "सर    मेरे   पापा"
        )

        self.assertEqual(result["mapped_words"], 3)

    def test_word_count_consistency(self):

        result = build_hinglish_word_mapping(
            "मैं आज कॉलेज आया।"
        )

        self.assertEqual(
            result["source_word_count"],
            result["subtitle_word_count"]
        )

    def test_normalized_source(self):

        result = build_hinglish_word_mapping(
            "सर।"
        )

        self.assertEqual(
            result["mappings"][0]["normalized_source"],
            "सर"
        )

    def test_ambiguous_technical_token(self):

        result = build_hinglish_word_mapping(
            "Python 3.12 सीखना है।"
        )

        self.assertFalse(result["mapping_valid"])

        self.assertEqual(
            result["mapping_mode"],
            "dialogue_level_fallback"
        )

    def test_currency_expansion(self):

        result = build_hinglish_word_mapping(
            "मेरे पास ₹500 हैं।"
        )

        self.assertFalse(result["mapping_valid"])
        self.assertTrue(result["review_required"])

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            build_hinglish_word_mapping("")

    def test_invalid_input(self):

        with self.assertRaises(ValueError):
            build_hinglish_word_mapping(None)

    def test_no_fabricated_timing(self):

        result = build_hinglish_word_mapping(
            "सर मेरे पापा का गुस्सा।"
        )

        self.assertFalse(result["timing_assigned"])

        for word in result["mappings"]:

            self.assertNotIn("start", word)
            self.assertNotIn("end", word)

    def test_production_safety(self):

        result = build_hinglish_word_mapping(
            "सर मेरे पापा का गुस्सा।"
        )

        self.assertFalse(result["production_ready"])

    def test_deterministic_output(self):

        text = "सर मेरे पापा का गुस्सा।"

        self.assertEqual(
            build_hinglish_word_mapping(text),
            build_hinglish_word_mapping(text)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
