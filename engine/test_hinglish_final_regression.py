import unittest
import re
import time

from unittest.mock import patch

from unified_hinglish_engine import generate_hinglish


class FinalTransliterationTests(unittest.TestCase):

    def test_known_dialogues(self):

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
                "आज स्कूल में क्रिकेट मैच है।",
                "aaj school mein cricket match hai."
            ),
            (
                "मेरे पास सिर्फ ५०० रुपये हैं।",
                "mere paas sirf 500 rupaye hain."
            ),
            (
                "भाई भाई, जल्दी चलो!",
                "bhai bhai, jaldi chalo!"
            ),
            (
                "आपका नाम क्या है?",
                "aapka naam kya hai?"
            ),
            (
                "कल सुबह जल्दी उठना है।",
                "kal subah jaldi uthna hai."
            ),
            (
                "मुझे नया फोन खरीदना है।",
                "mujhe naya phone kharidna hai."
            ),
            (
                "आ रही है।",
                "aa rahi hai."
            )
        ]

        for source, expected in cases:

            with self.subTest(source=source):

                result = generate_hinglish(
                    source,
                    use_ai=False
                )

                print("SOURCE:", source)
                print("FINAL:", result["text"])

                self.assertEqual(
                    result["text"],
                    expected
                )

    def test_unseen_dialogues(self):

        cases = [
            "आज बारिश होने वाली है।",
            "तुम अपना काम समय पर पूरा करो।",
            "मुझे अगले महीने मुंबई जाना है।",
            "हम सभी मिलकर खाना बनाएंगे।",
            "तुम इतनी जल्दी क्यों चले गए?",
            "मेरे दोस्त ने मुझे जन्मदिन पर बुलाया।",
            "कल हमारी नई फिल्म रिलीज होगी।",
            "आज बिजली चली गई थी।",
            "तुम्हारा परिवार कैसा है?",
            "हमें पर्यावरण की रक्षा करनी चाहिए।",
            "मुझे संगीत सुनना पसंद है।",
            "उसने बहुत मेहनत की है।",
            "क्या तुम मेरे साथ चलोगे?",
            "आज अस्पताल में बहुत भीड़ थी।",
            "हमारी यात्रा बहुत शानदार थी।"
        ]

        for source in cases:

            with self.subTest(source=source):

                result = generate_hinglish(
                    source,
                    use_ai=False
                )

                print("UNSEEN:", source)
                print("FINAL:", result["text"])
                print("REVIEW:", result["review_required"])

                self.assertTrue(
                    result["text"].isascii()
                )

                self.assertTrue(
                    result["text"].strip()
                )

                self.assertGreater(
                    result["total_words"],
                    0
                )

                self.assertEqual(
                    len(source.split()),
                    len(result["text"].split())
                )

    def test_english_preservation(self):

        cases = [
            "आज Python और Java सीखना है।",
            "मेरा RTX 3050 GPU काम कर रहा है।",
            "हम कल Hyderabad जाएंगे।",
            "मुझे OpenAI और GitHub पसंद हैं।",
            "आज Machine Learning की class है।",
            "मेरा Wi-Fi काम नहीं कर रहा है।",
            "आज meeting 10:30 AM पर है।"
        ]

        for source in cases:

            with self.subTest(source=source):

                result = generate_hinglish(
                    source,
                    use_ai=False
                )

                original = re.findall(
                    r"[A-Za-z0-9]+",
                    source
                )

                output = re.findall(
                    r"[A-Za-z0-9]+",
                    result["text"]
                )

                position = 0

                for token in original:

                    position = output.index(
                        token,
                        position
                    ) + 1

    def test_punctuation_preservation(self):

        source = "भाई, क्या हुआ? जल्दी चलो!"

        result = generate_hinglish(
            source,
            use_ai=False
        )

        for mark in [",", "?", "!"]:

            self.assertEqual(
                source.count(mark),
                result["text"].count(mark)
            )

    def test_malicious_ai_candidates(self):

        for candidate in [
            "water",
            "<script>",
            "123",
            "two words",
            "",
            None
        ]:

            with self.subTest(candidate=candidate):

                with patch(
                    "unified_hinglish_engine.request_refinements",
                    return_value={"पानी": candidate}
                ):

                    result = generate_hinglish("पानी")

                    self.assertNotEqual(
                        result["text"],
                        candidate
                    )

                    self.assertTrue(
                        result["review_required"]
                    )

    def test_ai_failure_recovery(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            side_effect=TimeoutError("AI timeout")
        ):

            result = generate_hinglish(
                "मुझे पानी चाहिए।"
            )

            self.assertEqual(
                result["backend"],
                "deterministic_fallback"
            )

            self.assertTrue(
                result["review_required"]
            )

            self.assertTrue(
                result["text"].isascii()
            )

    def test_review_report_integrity(self):

        result = generate_hinglish(
            "मुझे तुम्हारी मदद चाहिए।",
            use_ai=False
        )

        self.assertEqual(
            result["total_words"],
            len(result["word_reports"])
        )

        self.assertEqual(
            result["total_words"],
            result["protected_words"]
            + result["unknown_words"]
        )

        for report in result["word_reports"]:

            self.assertIn("source", report)
            self.assertIn("selected", report)
            self.assertIn("status", report)
            self.assertIn("review_required", report)

    def test_deterministic_stress(self):

        source = (
            "आज स्कूल में क्रिकेट मैच है। "
            "मेरा laptop काम नहीं कर रहा है।"
        )

        expected = generate_hinglish(
            source,
            use_ai=False
        )["text"]

        started = time.perf_counter()

        for _ in range(500):

            result = generate_hinglish(
                source,
                use_ai=False
            )

            self.assertEqual(
                result["text"],
                expected
            )

        elapsed = time.perf_counter() - started

        print("=" * 60)
        print("STRESS ITERATIONS: 500")
        print("EXECUTION TIME:", round(elapsed, 4))
        print(
            "AVERAGE MS:",
            round(elapsed * 1000 / 500, 4)
        )
        print("CONSISTENCY: PASSED")

    def test_invalid_input(self):

        for source in [
            "",
            "   ",
            None,
            123,
            [],
            {}
        ]:

            with self.subTest(source=source):

                with self.assertRaises(ValueError):

                    generate_hinglish(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
