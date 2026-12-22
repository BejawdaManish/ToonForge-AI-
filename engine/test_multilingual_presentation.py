import unittest

from copy import deepcopy

from subtitle_priority_engine import (
    resolve_priority_subtitle
)

from protected_hinglish_engine import (
    generate_protected_hinglish
)

from unified_presentation_timing_engine import (
    adapt_presentation_timing
)


class MultilingualTimingTests(unittest.TestCase):

    def test_english(self):

        line = {
            "speaker": "A",
            "text": "Hello everyone"
        }

        result = resolve_priority_subtitle(
            line, "en", "english"
        )

        self.assertEqual(
            result["subtitle_text"],
            "Hello everyone"
        )

    def test_hindi(self):

        line = {
            "speaker": "A",
            "text": "नमस्ते दोस्तों"
        }

        result = resolve_priority_subtitle(
            line, "hi", "hindi"
        )

        self.assertEqual(
            result["subtitle_text"],
            line["text"]
        )

    def test_automatic_hinglish(self):

        line = {
            "speaker": "A",
            "text": "तुम्हारे नंबर कितने आए?"
        }

        generated = generate_protected_hinglish(
            line["text"],
            use_ai=False
        )

        result = resolve_priority_subtitle(
            line,
            "hi",
            "hinglish",
            automatic_text=generated["text"]
        )

        self.assertTrue(
            result["subtitle_text"].isascii()
        )

        self.assertEqual(
            result["subtitle_source"],
            "automatic_hinglish"
        )

        self.assertIn(
            "number",
            result["subtitle_text"].lower()
        )

    def test_manual_priority(self):

        line = {
            "speaker": "A",
            "text": "नमस्ते दोस्तों",
            "subtitle_text": "Namaste dosto!"
        }

        result = resolve_priority_subtitle(
            line,
            "hi",
            "hinglish",
            automatic_text="Incorrect subtitle"
        )

        self.assertEqual(
            result["subtitle_text"],
            "Namaste dosto!"
        )

    def test_protected_english(self):

        text = "आज Python और ChatGPT सीखेंगे।"

        result = generate_protected_hinglish(
            text,
            use_ai=False
        )

        self.assertIn("Python", result["text"])
        self.assertIn("ChatGPT", result["text"])

    def test_deterministic_generation(self):

        text = "तुम्हारे नंबर कितने आए?"

        first = generate_protected_hinglish(
            text,
            use_ai=False
        )

        second = generate_protected_hinglish(
            text,
            use_ai=False
        )

        self.assertEqual(first["text"], second["text"])

    def test_missing_automatic_subtitle(self):

        with self.assertRaises(ValueError):

            resolve_priority_subtitle(
                {
                    "speaker": "A",
                    "text": "नमस्ते"
                },
                "hi",
                "hinglish"
            )

    def test_unsafe_subtitle(self):

        with self.assertRaises(ValueError):

            resolve_priority_subtitle(
                {
                    "speaker": "A",
                    "text": "Hello {unsafe}"
                },
                "en",
                "english"
            )

    def test_input_preservation(self):

        line = {
            "speaker": "A",
            "text": "नमस्ते दोस्तों",
            "subtitle_text": "Namaste dosto!"
        }

        original = deepcopy(line)

        resolve_priority_subtitle(
            line, "hi", "hinglish"
        )

        self.assertEqual(line, original)

    def test_no_unverified_highlighting(self):

        for language, mode, text in (
            ("en", "english", "Hello"),
            ("hi", "hindi", "नमस्ते"),
            ("hi", "hinglish", "नमस्ते")
        ):

            result = resolve_priority_subtitle(
                {
                    "speaker": "A",
                    "text": text
                },
                language,
                mode,
                automatic_text="Namaste"
            )

            self.assertFalse(
                result["word_highlighting_allowed"]
            )

            self.assertFalse(
                result["production_ready"]
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
