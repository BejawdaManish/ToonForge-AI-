import unittest

from unittest.mock import patch

from protected_hinglish_engine import (
    generate_protected_hinglish
)


class ProtectedHinglishTests(unittest.TestCase):

    def generate(self, source):

        return generate_protected_hinglish(
            source,
            use_ai=False
        )

    def test_mixed_dialogue(self):

        result = self.generate(
            "मुझे Python और Java सीखना है।"
        )

        self.assertEqual(
            result["text"],
            "mujhe Python aur Java seekhna hai."
        )

        self.assertTrue(
            result["token_integrity"]["valid"]
        )

        self.assertEqual(
            result["restored_tokens"],
            2
        )

    def test_english_only(self):

        source = "Sir, I completed my assignment."

        result = self.generate(source)

        self.assertEqual(result["text"], source)

    def test_hindi_only(self):

        result = self.generate(
            "भाई भाई, जल्दी चलो!"
        )

        self.assertEqual(
            result["text"],
            "bhai bhai, jaldi chalo!"
        )

    def test_currency_normalization(self):

        result = self.generate(
            "इसकी कीमत ₹500 है।"
        )

        self.assertIn(
            "Rs. 500",
            result["text"]
        )

        self.assertEqual(
            result["normalization_changes"],
            1
        )

    def test_unicode_quotes(self):

        result = self.generate(
            "आज “Python” की class है।"
        )

        self.assertEqual(
            result["text"],
            'aaj "Python" ki class hai.'
        )

    def test_programming_symbols(self):

        result = self.generate(
            "मुझे C++ और C# सीखना है।"
        )

        self.assertEqual(
            result["text"],
            "mujhe C++ aur C# seekhna hai."
        )

    def test_technical_content(self):

        cases = [
            "RTX 3050 GPU",
            "Python 3.12.6",
            "Wi-Fi",
            "Node.js",
            "HTML/CSS",
            "OpenAI",
            "GitHub",
            "16GB RAM",
            "720x1280",
            "95%",
            "10:30 AM",
            "7.60",
            "Research & Development"
        ]

        for value in cases:

            with self.subTest(value=value):

                result = self.generate(
                    f"मुझे {value} पसंद है।"
                )

                self.assertIn(
                    value,
                    result["text"]
                )

                self.assertTrue(
                    result["token_integrity"]["valid"]
                )

    def test_complex_tokens(self):

        cases = [
            "student@example.com",
            "https://example.com?a=1&b=2",
            r"C:\Users\Asus\video.mp4",
            "final_video.mp4",
            "@ToonForge",
            "#Shorts",
            "character_01.blend",
            "input/output",
            "(AI)"
        ]

        for value in cases:

            with self.subTest(value=value):

                result = self.generate(
                    f"मुझे {value} भेजो।"
                )

                self.assertIn(
                    value,
                    result["text"]
                )

                self.assertTrue(
                    result["token_integrity"]["valid"]
                )

    def test_repeated_tokens(self):

        result = self.generate(
            "Python Python और Python"
        )

        self.assertEqual(
            result["text"].count("Python"),
            3
        )

        self.assertEqual(
            result["restored_tokens"],
            3
        )

    def test_adjacent_tokens(self):

        result = self.generate(
            "PythonऔरJava"
        )

        self.assertEqual(
            result["text"],
            "PythonaurJava"
        )

    def test_placeholder_collision(self):

        source = (
            "TFPROTECTEDTOKEN000000END "
            "और Python"
        )

        result = self.generate(source)

        self.assertIn(
            "TFPROTECTEDTOKEN000000END",
            result["text"]
        )

        self.assertTrue(
            result["token_integrity"]["valid"]
        )

    def test_ai_translation_rejection(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            return_value={"पानी": "water"}
        ):

            result = generate_protected_hinglish(
                "Python पानी Java"
            )

            self.assertNotIn(
                "water",
                result["text"]
            )

            self.assertTrue(
                result["review_required"]
            )

            self.assertTrue(
                result["token_integrity"]["valid"]
            )

    def test_ai_failure_recovery(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            side_effect=TimeoutError("AI timeout")
        ):

            result = generate_protected_hinglish(
                "Python पानी Java"
            )

            self.assertEqual(
                result["backend"],
                "deterministic_fallback"
            )

            self.assertTrue(
                result["token_integrity"]["valid"]
            )

            self.assertIn(
                "Python",
                result["text"]
            )

            self.assertIn(
                "Java",
                result["text"]
            )

    def test_corrupted_placeholder_rejection(self):

        with patch(
            "protected_hinglish_engine.generate_hinglish",
            return_value={
                "text": "mujhe Java pasand hai."
            }
        ):

            with self.assertRaises(ValueError):

                self.generate(
                    "मुझे Python पसंद है।"
                )

    def test_unsupported_unicode(self):

        with self.assertRaises(ValueError):

            self.generate(
                "Hello \U0001f600"
            )

    def test_report_integrity(self):

        result = self.generate(
            "आज “Python” की कीमत ₹500 है।"
        )

        self.assertEqual(
            result["english_token_count"],
            result["restored_tokens"]
        )

        self.assertEqual(
            result["normalization_changes"],
            3
        )

        self.assertTrue(
            result["token_integrity"]["valid"]
        )

        self.assertNotIn(
            "TFPROTECTEDTOKEN",
            result["text"]
        )

        self.assertNotIn(
            "TFPROTECTEDTOKEN",
            result["baseline"]
        )

    def test_deterministic_consistency(self):

        source = (
            "आज “Python” और Java की "
            "class 10:30 AM पर है।"
        )

        expected = self.generate(source)["text"]

        for _ in range(100):

            self.assertEqual(
                self.generate(source)["text"],
                expected
            )

    def test_invalid_input(self):

        for source in ["", "   ", None, 123, [], {}]:

            with self.assertRaises(ValueError):

                self.generate(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
