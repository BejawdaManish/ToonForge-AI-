import unittest

from hinglish_pronunciation_engine import (
    natural_hinglish,
    LOANWORDS,
    COMMON_PRONUNCIATIONS
)

from subtitle_word_grouping_engine import (
    build_subtitle_word_groups
)


class VocabularyTests(unittest.TestCase):

    def test_number(self):
        self.assertEqual(
            natural_hinglish("नंबर"),
            "number"
        )

    def test_number_variant(self):
        self.assertEqual(
            natural_hinglish("नम्बर"),
            "number"
        )

    def test_result(self):
        self.assertEqual(
            natural_hinglish("रिजल्ट"),
            "result"
        )

    def test_papa(self):
        self.assertEqual(
            natural_hinglish("पापा"),
            "papa"
        )

    def test_aaye(self):
        self.assertEqual(
            natural_hinglish("आए"),
            "aaye"
        )

    def test_sabse(self):
        self.assertEqual(
            natural_hinglish("सबसे"),
            "sabse"
        )

    def test_isiliye(self):
        self.assertEqual(
            natural_hinglish("इसीलिए"),
            "isiliye"
        )

    def test_darr(self):
        self.assertEqual(
            natural_hinglish("डर"),
            "darr"
        )

    def test_loanword_dictionary(self):

        for source, expected in LOANWORDS.items():

            with self.subTest(source=source):

                self.assertEqual(
                    natural_hinglish(source),
                    expected
                )

    def test_pronunciation_dictionary(self):

        for source, expected in (
            COMMON_PRONUNCIATIONS.items()
        ):

            with self.subTest(source=source):

                self.assertEqual(
                    natural_hinglish(source),
                    expected
                )

    def test_english_preservation(self):

        self.assertEqual(
            natural_hinglish("Python API नंबर"),
            "Python API number"
        )

    def test_numeric_preservation(self):

        self.assertEqual(
            natural_hinglish("नंबर 100"),
            "number 100"
        )

    def test_devanagari_digits(self):

        self.assertEqual(
            natural_hinglish("नंबर १००"),
            "number 100"
        )

    def test_punctuation(self):

        self.assertEqual(
            natural_hinglish("नंबर? रिजल्ट।"),
            "number? result."
        )

    def test_dialogue_one(self):

        self.assertEqual(
            natural_hinglish(
                "बताओ दुनिया में सबसे तेज क्या है?"
            ),
            "batao duniya mein sabse tez kya hai?"
        )

    def test_dialogue_two(self):

        self.assertEqual(
            natural_hinglish(
                "सर मेरे पापा का गुस्सा।"
            ),
            "sir mere papa ka gussa."
        )

    def test_dialogue_three(self):

        self.assertEqual(
            natural_hinglish(
                "ऐसा क्यों कह रहे हो?"
            ),
            "aisa kyun keh rahe ho?"
        )

    def test_dialogue_four(self):

        self.assertEqual(
            natural_hinglish(
                "रिजल्ट आने से पहले ही डांटते हैं।"
            ),
            "result aane se pehle hi daantte hain."
        )

    def test_dialogue_five(self):

        self.assertEqual(
            natural_hinglish(
                "लेकिन तुम्हारे नंबर कितने आए?"
            ),
            "lekin tumhare number kitne aaye?"
        )

    def test_dialogue_six(self):

        self.assertEqual(
            natural_hinglish(
                "सर इसीलिए तो डर रहा हूं।"
            ),
            "sir isiliye toh darr raha hoon."
        )

    def test_word_grouping(self):

        report = build_subtitle_word_groups(
            "सर मेरे पापा का गुस्सा।"
        )

        self.assertTrue(report["grouping_valid"])

        self.assertEqual(
            report["subtitle"],
            "sir mere papa ka gussa."
        )

        self.assertEqual(
            report["complex_groups"],
            0
        )

    def test_deterministic_output(self):

        text = "तुम्हारे नंबर कितने आए?"

        self.assertEqual(
            natural_hinglish(text),
            natural_hinglish(text)
        )

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            natural_hinglish("")


if __name__ == "__main__":
    unittest.main(verbosity=2)
