import unittest

from deterministic_hinglish_engine import (
    deterministic_hinglish
)


class CharacterCorrectionTests(unittest.TestCase):

    def test_character_corrections(self):

        cases = [
            ("कहाँ", "kahaan"),
            ("कृपया", "kripayaa"),
            ("डॉक्टर", "doktar"),
            ("कॉलेज", "college"),
            ("ऑफिस", "ophis"),
            ("बॉल", "bol"),
            ("फ़ोन", "fon"),
            ("ज़िंदगी", "zindagee"),
            ("ख़ुशी", "khushee"),
            ("ग़लत", "galat"),
            ("पढ़ाई", "parhaaee"),
            ("लड़का", "larakaa"),
            ("चाँद", "chaand"),
            ("माँ", "maan"),
            ("हूँ", "hoon"),
            ("ऋषि", "rishi"),
            ("ज्ञान", "gyaan"),
            ("क्षमा", "kshamaa"),
            ("ट्रेन", "tren"),
            ("स्कूल", "skool"),
        ]

        for source, expected in cases:

            with self.subTest(source=source):

                actual = deterministic_hinglish(source)

                print("SOURCE:", source)
                print("ACTUAL:", actual)
                print("EXPECTED:", expected)

                self.assertEqual(actual, expected)

    def test_mixed_language(self):

        result = deterministic_hinglish(
            "डॉक्टर ने Python और AI के बारे में कहा।"
        )

        self.assertIn("Python", result)
        self.assertIn("AI", result)
        self.assertTrue(result.isascii())

    def test_unsupported_characters_removed(self):

        for word in ("डॉक्टर", "ऑफिस", "बॉल"):

            self.assertTrue(
                deterministic_hinglish(word).isascii()
            )

    def test_repeated_words(self):

        self.assertEqual(
            deterministic_hinglish("माँ माँ"),
            "maan maan"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
