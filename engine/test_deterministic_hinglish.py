import unittest

from deterministic_hinglish_engine import (
    deterministic_hinglish
)


class HinglishTests(unittest.TestCase):

    def test_baseline(self):

        cases = [
            (
                "सर, आज मैं कॉलेज देर से आया।",
                "sir, aaj main college der se aaya."
            ),
            (
                "मुझे Python programming सीखनी है।",
                "mujhe Python programming seekhni hai."
            ),
            (
                "भाई, मेरा laptop काम नहीं कर रहा है।",
                "bhai, mera laptop kaam nahi kar raha hai."
            ),
            (
                "तुमने assignment complete किया क्या?",
                "tumne assignment complete kiya kya?"
            ),
            (
                "नहीं सर, मेरा internet काम नहीं कर रहा था।",
                "nahi sir, mera internet kaam nahi kar raha tha."
            ),
            (
                "आज हमारी AI project की presentation है।",
                "aaj hamari AI project ki presentation hai."
            ),
            (
                "मेरे पास सिर्फ 500 रुपये हैं।",
                "mere paas sirf 500 rupaye hain."
            ),
            (
                "मैंने homework नहीं किया क्योंकि मैं सो गया था।",
                "maine homework nahi kiya kyonki main so gaya tha."
            ),
            (
                "भाई भाई, जल्दी चलो!",
                "bhai bhai, jaldi chalo!"
            ),
            (
                "Sir, I completed my assignment.",
                "Sir, I completed my assignment."
            ),
        ]

        for source, expected in cases:

            with self.subTest(source=source):

                actual = deterministic_hinglish(source)

                print("SOURCE:", source)
                print("OUTPUT:", actual)

                self.assertEqual(actual, expected)

    def test_english_preservation(self):

        text = "Python AI ChatGPT RTX 3050"

        self.assertEqual(
            deterministic_hinglish(text),
            text
        )

    def test_numbers(self):

        self.assertEqual(
            deterministic_hinglish("५०० रुपये"),
            "500 rupaye"
        )

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            deterministic_hinglish("")

    def test_invalid_input(self):

        with self.assertRaises(ValueError):
            deterministic_hinglish(None)

    def test_deterministic_output(self):

        text = "भाई, मेरा laptop काम नहीं कर रहा है।"

        expected = deterministic_hinglish(text)

        for _ in range(20):
            self.assertEqual(
                deterministic_hinglish(text),
                expected
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
