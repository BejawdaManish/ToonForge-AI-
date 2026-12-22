import unittest

from english_token_protection_engine import (
    protect_english_tokens
)

from english_token_integrity_engine import (
    validate_token_integrity,
    restore_validated_tokens
)


class TokenIntegrityTests(unittest.TestCase):

    def setUp(self):

        self.source = "मुझे Python और Java पसंद हैं।"

        self.protection = protect_english_tokens(
            self.source
        )

        self.text = self.protection["protected_text"]

        self.first, self.second = list(
            self.protection["mapping"]
        )

    def test_valid_tokens(self):

        report = validate_token_integrity(
            self.text,
            self.protection
        )

        self.assertTrue(report["valid"])
        self.assertEqual(report["expected_count"], 2)
        self.assertEqual(report["detected_count"], 2)

    def test_missing_token(self):

        corrupted = self.text.replace(
            self.first, ""
        )

        report = validate_token_integrity(
            corrupted,
            self.protection
        )

        self.assertFalse(report["valid"])
        self.assertIn(self.first, report["missing"])

    def test_duplicate_token(self):

        corrupted = self.text + " " + self.first

        report = validate_token_integrity(
            corrupted,
            self.protection
        )

        self.assertFalse(report["valid"])
        self.assertIn(
            self.first,
            report["duplicates"]
        )

    def test_unexpected_token(self):

        corrupted = (
            self.text
            + " "
            + self.protection["prefix"]
            + "999999END"
        )

        report = validate_token_integrity(
            corrupted,
            self.protection
        )

        self.assertFalse(report["valid"])
        self.assertTrue(report["unexpected"])

    def test_reordered_tokens(self):

        corrupted = (
            self.second + " aur " + self.first
        )

        report = validate_token_integrity(
            corrupted,
            self.protection
        )

        self.assertFalse(report["valid"])
        self.assertTrue(report["reordered"])

    def test_modified_placeholder(self):

        corrupted = self.text.replace(
            self.first,
            self.first.lower()
        )

        report = validate_token_integrity(
            corrupted,
            self.protection
        )

        self.assertFalse(report["valid"])
        self.assertTrue(report["malformed"])

    def test_truncated_placeholder(self):

        corrupted = self.text.replace(
            self.first,
            self.first[:-2]
        )

        report = validate_token_integrity(
            corrupted,
            self.protection
        )

        self.assertFalse(report["valid"])
        self.assertTrue(report["malformed"])

    def test_validated_restoration(self):

        result = restore_validated_tokens(
            self.text,
            self.protection
        )

        self.assertEqual(
            result["text"],
            self.source
        )

        self.assertEqual(
            result["restored_tokens"],
            2
        )

    def test_corrupted_restoration_rejection(self):

        corrupted = self.text.replace(
            self.first, ""
        )

        with self.assertRaises(ValueError):

            restore_validated_tokens(
                corrupted,
                self.protection
            )

    def test_no_english_tokens(self):

        source = "मुझे पढ़ना पसंद है।"

        protection = protect_english_tokens(
            source
        )

        report = validate_token_integrity(
            source,
            protection
        )

        self.assertTrue(report["valid"])
        self.assertEqual(report["expected_count"], 0)

    def test_repeated_english_words(self):

        source = "Python Python और Python"

        protection = protect_english_tokens(
            source
        )

        result = restore_validated_tokens(
            protection["protected_text"],
            protection
        )

        self.assertEqual(result["text"], source)
        self.assertEqual(result["restored_tokens"], 3)

    def test_technical_content(self):

        cases = [
            "C++ और C#",
            "Python 3.12.6",
            "RTX 3050 GPU",
            "https://example.com?a=1&b=2",
            "student@example.com",
            r"C:\Users\Asus\video.mp4",
            "@ToonForge #Shorts",
            "720x1280 95% 10:30 AM",
            "Research & Development",
            "OpenAI GitHub NVIDIA"
        ]

        for source in cases:

            with self.subTest(source=source):

                protection = protect_english_tokens(
                    source
                )

                result = restore_validated_tokens(
                    protection["protected_text"],
                    protection
                )

                self.assertEqual(
                    result["text"],
                    source
                )

    def test_placeholder_collision(self):

        source = (
            "TFPROTECTEDTOKEN000000END "
            "और Python"
        )

        protection = protect_english_tokens(
            source
        )

        result = restore_validated_tokens(
            protection["protected_text"],
            protection
        )

        self.assertEqual(result["text"], source)

    def test_invalid_input(self):

        for value in [None, 123, [], {}]:

            with self.assertRaises(ValueError):

                validate_token_integrity(
                    value,
                    self.protection
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
