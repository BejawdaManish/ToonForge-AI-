import unittest

from subtitle_character_normalization_engine import (
    normalize_special_characters
)

from unified_hinglish_engine import generate_hinglish


class CharacterNormalizationTests(unittest.TestCase):

    def test_indian_currency(self):

        cases = [
            ("₹500", "Rs. 500"),
            ("₹ 500", "Rs. 500"),
            ("₹1500.50", "Rs. 1500.50"),
            ("₹५००", "Rs. ५००"),
        ]

        for source, expected in cases:

            with self.subTest(source=source):

                result = normalize_special_characters(
                    source
                )

                self.assertEqual(
                    result["text"],
                    expected
                )

    def test_international_currency(self):

        cases = [
            ("€100", "EUR 100"),
            ("£50", "GBP 50"),
            ("¥1000", "JPY 1000"),
            ("$100", "$100"),
        ]

        for source, expected in cases:

            result = normalize_special_characters(
                source
            )

            self.assertEqual(
                result["text"],
                expected
            )

    def test_quotation_marks(self):

        cases = [
            ("“Python”", '"Python"'),
            ("‘Hello’", "'Hello'"),
            ("It’s working", "It's working"),
        ]

        for source, expected in cases:

            result = normalize_special_characters(
                source
            )

            self.assertEqual(
                result["text"],
                expected
            )

    def test_dash_normalization(self):

        cases = [
            ("90–100", "90-100"),
            ("Hello—World", "Hello-World"),
            ("−10", "-10"),
        ]

        for source, expected in cases:

            result = normalize_special_characters(
                source
            )

            self.assertEqual(
                result["text"],
                expected
            )

    def test_ellipsis(self):

        result = normalize_special_characters(
            "Wait…"
        )

        self.assertEqual(
            result["text"],
            "Wait..."
        )

    def test_mathematical_symbols(self):

        cases = [
            ("720×1280", "720x1280"),
            ("10÷2", "10/2"),
            ("10±2", "10+/-2"),
            ("x≤10", "x<=10"),
            ("x≥5", "x>=5"),
            ("x≠0", "x!=0"),
        ]

        for source, expected in cases:

            result = normalize_special_characters(
                source
            )

            self.assertEqual(
                result["text"],
                expected
            )

    def test_temperature(self):

        result = normalize_special_characters(
            "30°C"
        )

        self.assertEqual(
            result["text"],
            "30 deg C"
        )

    def test_trademark_symbols(self):

        cases = [
            ("OpenAI™", "OpenAI(TM)"),
            ("Copyright ©", "Copyright (C)"),
            ("Brand®", "Brand(R)"),
        ]

        for source, expected in cases:

            result = normalize_special_characters(
                source
            )

            self.assertEqual(
                result["text"],
                expected
            )

    def test_ascii_preservation(self):

        cases = [
            "C++",
            "C#",
            "Wi-Fi",
            "Python 3.12.6",
            "student@example.com",
            "https://example.com?a=1&b=2",
            r"C:\Users\Asus\video.mp4",
            "@ToonForge",
            "#Shorts",
            "95%",
            "10:30 AM",
        ]

        for source in cases:

            result = normalize_special_characters(
                source
            )

            self.assertEqual(
                result["text"],
                source
            )

            self.assertEqual(
                result["total_changes"],
                0
            )

    def test_hindi_preservation(self):

        source = "मुझे हिंदी सीखनी है।"

        result = normalize_special_characters(
            source
        )

        self.assertEqual(
            result["text"],
            source
        )

    def test_currency_integration(self):

        source = "इसकी कीमत ₹500 है।"

        normalized = normalize_special_characters(
            source
        )

        result = generate_hinglish(
            normalized["text"],
            use_ai=False
        )

        print("SOURCE:", source)
        print("FINAL:", result["text"])

        self.assertIn(
            "Rs. 500",
            result["text"]
        )

        self.assertTrue(
            result["text"].isascii()
        )

    def test_quotation_integration(self):

        source = "आज “Python” की class है।"

        normalized = normalize_special_characters(
            source
        )

        result = generate_hinglish(
            normalized["text"],
            use_ai=False
        )

        print("SOURCE:", source)
        print("FINAL:", result["text"])

        self.assertEqual(
            result["text"],
            'aaj "Python" ki class hai.'
        )

    def test_unsupported_unicode(self):

        source = "Hello \U0001f600"

        result = normalize_special_characters(
            source
        )

        self.assertTrue(
            result["review_required"]
        )

        self.assertIn(
            "\U0001f600",
            result["unsupported_characters"]
        )

        self.assertEqual(
            result["text"],
            source
        )

    def test_change_report(self):

        result = normalize_special_characters(
            "₹500 और ₹100"
        )

        self.assertEqual(
            result["total_changes"],
            2
        )

        self.assertEqual(
            result["changes"][0]["count"],
            2
        )

    def test_idempotence(self):

        source = "आज “Python” की कीमत ₹500 है।"

        first = normalize_special_characters(
            source
        )

        second = normalize_special_characters(
            first["text"]
        )

        self.assertEqual(
            first["text"],
            second["text"]
        )

        self.assertEqual(
            second["total_changes"],
            0
        )

    def test_invalid_input(self):

        for source in [None, 123, [], {}]:

            with self.assertRaises(ValueError):

                normalize_special_characters(
                    source
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
