import unittest

from english_token_protection_engine import (
    extract_protected_tokens,
    protect_english_tokens,
    restore_english_tokens
)


class EnglishTokenProtectionTests(unittest.TestCase):

    def test_basic_extraction(self):

        tokens = extract_protected_tokens(
            "मुझे Python और Java सीखना है।"
        )

        self.assertEqual(
            [token["text"] for token in tokens],
            ["Python", "Java"]
        )

    def test_technical_symbols(self):

        cases = [
            "C++",
            "C#",
            "Wi-Fi",
            "Node.js",
            "HTML/CSS",
            "RTX 3050",
            "Python 3.12.6",
            "95%",
            "10:30",
            "720x1280",
            "7.60",
            "16GB",
            "Research & Development"
        ]

        for value in cases:

            with self.subTest(value=value):

                source = f"मुझे {value} पसंद है।"

                protected = protect_english_tokens(
                    source
                )

                restored = restore_english_tokens(
                    protected["protected_text"],
                    protected
                )

                self.assertEqual(restored, source)

    def test_complex_tokens(self):

        cases = [
            "student@example.com",
            "https://example.com?a=1&b=2",
            "final_video.mp4",
            r"C:\Users\Asus\video.mp4",
            "@ToonForge",
            "#Shorts",
            "character_01.blend",
            "input/output",
            "(AI)",
            "$500",
            "name@example.com"
        ]

        for value in cases:

            with self.subTest(value=value):

                source = f"मुझे {value} भेजो।"

                protected = protect_english_tokens(
                    source
                )

                self.assertEqual(
                    protected["total_tokens"],
                    1
                )

                self.assertEqual(
                    protected["tokens"][0]["text"],
                    value
                )

                restored = restore_english_tokens(
                    protected["protected_text"],
                    protected
                )

                self.assertEqual(restored, source)

    def test_case_preservation(self):

        source = "OpenAI और GitHub और NVIDIA"

        result = protect_english_tokens(source)

        self.assertEqual(
            list(result["mapping"].values()),
            ["OpenAI", "GitHub", "NVIDIA"]
        )

    def test_repeated_tokens(self):

        source = "Python Python और Python"

        result = protect_english_tokens(source)

        self.assertEqual(result["total_tokens"], 3)

        self.assertEqual(
            len(result["mapping"]),
            3
        )

        self.assertEqual(
            restore_english_tokens(
                result["protected_text"],
                result
            ),
            source
        )

    def test_hindi_only(self):

        source = "मुझे पढ़ना पसंद है।"

        result = protect_english_tokens(source)

        self.assertEqual(result["total_tokens"], 0)

        self.assertEqual(
            result["protected_text"],
            source
        )

    def test_english_only(self):

        source = "Sir, I completed my assignment."

        result = protect_english_tokens(source)

        restored = restore_english_tokens(
            result["protected_text"],
            result
        )

        self.assertEqual(restored, source)

    def test_missing_placeholder(self):

        result = protect_english_tokens(
            "Python और Java"
        )

        placeholder = next(
            iter(result["mapping"])
        )

        corrupted = result["protected_text"].replace(
            placeholder,
            ""
        )

        with self.assertRaises(ValueError):

            restore_english_tokens(
                corrupted,
                result
            )

    def test_duplicate_placeholder(self):

        result = protect_english_tokens(
            "Python और Java"
        )

        placeholder = next(
            iter(result["mapping"])
        )

        corrupted = (
            result["protected_text"]
            + " "
            + placeholder
        )

        with self.assertRaises(ValueError):

            restore_english_tokens(
                corrupted,
                result
            )

    def test_reordered_placeholders(self):

        result = protect_english_tokens(
            "Python और Java"
        )

        first, second = list(result["mapping"])

        corrupted = second + " aur " + first

        with self.assertRaises(ValueError):

            restore_english_tokens(
                corrupted,
                result
            )

    def test_unknown_placeholder(self):

        result = protect_english_tokens(
            "Python और Java"
        )

        corrupted = (
            result["protected_text"]
            + " "
            + result["prefix"]
            + "999999END"
        )

        with self.assertRaises(ValueError):

            restore_english_tokens(
                corrupted,
                result
            )

    def test_placeholder_collision(self):

        source = (
            "TFPROTECTEDTOKEN000000END "
            "और Python"
        )

        result = protect_english_tokens(source)

        restored = restore_english_tokens(
            result["protected_text"],
            result
        )

        self.assertEqual(restored, source)

    def test_token_positions(self):

        source = "मुझे Python और Java पसंद है।"

        tokens = extract_protected_tokens(source)

        for token in tokens:

            self.assertEqual(
                source[token["start"]:token["end"]],
                token["text"]
            )

    def test_invalid_input(self):

        for source in [None, 123, [], {}]:

            with self.assertRaises(ValueError):

                protect_english_tokens(source)

    def test_empty_input(self):

        result = protect_english_tokens("")

        self.assertEqual(result["total_tokens"], 0)

        self.assertEqual(
            result["protected_text"],
            ""
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
