import unittest

from unittest.mock import patch

from unified_hinglish_engine import (
    generate_hinglish
)


class UnifiedHinglishTests(unittest.TestCase):

    def test_protected_dialogue(self):

        result = generate_hinglish(
            "भाई, मेरा laptop काम नहीं कर रहा है।",
            use_ai=False
        )

        self.assertEqual(
            result["text"],
            "bhai, mera laptop kaam nahi kar raha hai."
        )

    def test_english_bypass(self):

        with patch(
            "unified_hinglish_engine.request_refinements"
        ) as mock:

            source = "Sir, I completed my assignment."

            result = generate_hinglish(source)

            self.assertEqual(
                result["text"],
                source
            )

            self.assertFalse(
                result["review_required"]
            )

            mock.assert_not_called()

    def test_loanword_restoration(self):

        result = generate_hinglish(
            "आज स्कूल में क्रिकेट मैच है।",
            use_ai=False
        )

        self.assertEqual(
            result["text"],
            "aaj school mein cricket match hai."
        )

    def test_vowel_preservation(self):

        result = generate_hinglish(
            "आ रही है।",
            use_ai=False
        )

        self.assertEqual(
            result["text"],
            "aa rahi hai."
        )

    def test_number_preservation(self):

        result = generate_hinglish(
            "मेरे पास सिर्फ ५०० रुपये हैं।",
            use_ai=False
        )

        self.assertEqual(
            result["text"],
            "mere paas sirf 500 rupaye hain."
        )

    def test_repeated_words(self):

        result = generate_hinglish(
            "भाई भाई, जल्दी चलो!",
            use_ai=False
        )

        self.assertEqual(
            result["text"],
            "bhai bhai, jaldi chalo!"
        )

    def test_ai_translation_rejection(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            return_value={"पानी": "water"}
        ):

            result = generate_hinglish(
                "पानी"
            )

            self.assertNotEqual(
                result["text"],
                "water"
            )

            self.assertTrue(
                result["review_required"]
            )

            self.assertEqual(
                result["rejected_words"],
                1
            )

    def test_ai_unavailable(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            side_effect=RuntimeError(
                "Ollama unavailable"
            )
        ):

            result = generate_hinglish(
                "पानी"
            )

            self.assertEqual(
                result["backend"],
                "deterministic_fallback"
            )

            self.assertTrue(
                result["text"].isascii()
            )

            self.assertTrue(
                result["review_required"]
            )

    def test_protected_words_bypass_ai(self):

        with patch(
            "unified_hinglish_engine.request_refinements"
        ) as mock:

            result = generate_hinglish(
                "भाई जल्दी चलो!"
            )

            mock.assert_not_called()

            self.assertEqual(
                result["unknown_words"],
                0
            )

    def test_unverified_ai_suggestion(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            return_value={"तुम्हारी": "tumhari"}
        ):

            result = generate_hinglish(
                "तुम्हारी"
            )

            self.assertTrue(
                result["review_required"]
            )

            self.assertEqual(
                result["word_reports"][0]["candidate"],
                "tumhari"
            )

    def test_invalid_input(self):

        for source in ("", "   ", None, 123):

            with self.subTest(source=source):

                with self.assertRaises(ValueError):

                    generate_hinglish(source)

    def test_deterministic_consistency(self):

        source = "आज स्कूल में क्रिकेट मैच है।"

        expected = generate_hinglish(
            source,
            use_ai=False
        )["text"]

        for _ in range(20):

            result = generate_hinglish(
                source,
                use_ai=False
            )

            self.assertEqual(
                result["text"],
                expected
            )

    def test_missing_ai_word(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            return_value={}
        ):

            result = generate_hinglish(
                "पानी"
            )

            self.assertEqual(
                result["backend"],
                "deterministic_fallback"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
