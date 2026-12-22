import unittest

from hinglish_word_validation_engine import (
    validate_word,
    validate_refinements
)


class WordValidationTests(unittest.TestCase):

    def test_protected_words(self):

        cases = [
            ("नहीं", "nhi", "nahi"),
            ("रहा", "rha", "raha"),
            ("लेने", "leni", "lene"),
            ("में", "men", "mein"),
            ("क्रिकेट", "kriket", "cricket"),
            ("मैच", "maich", "match"),
            ("आ", "a", "aa"),
            ("चाहिए", "chaahiye", "chahiye"),
            ("डॉक्टर", "doktar", "doctor"),
            ("रुपये", "rupayee", "rupaye"),
            ("सीखना", "sekhna", "seekhna"),
            ("उठना", "uthana", "uthna"),
            ("आपका", "aapaka", "aapka"),
            ("खरीदना", "khareedana", "kharidna"),
        ]

        for source, candidate, expected in cases:

            with self.subTest(source=source):

                result = validate_word(
                    source,
                    candidate
                )

                print(
                    source,
                    "| AI:", candidate,
                    "| FINAL:", result["selected"],
                    "| STATUS:", result["status"]
                )

                self.assertEqual(
                    result["selected"],
                    expected
                )

                self.assertEqual(
                    result["status"],
                    "protected"
                )

    def test_translation_rejection(self):

        cases = [
            ("पानी", "water"),
            ("किताब", "book"),
            ("खुशी", "happiness"),
            ("दोस्त", "friend"),
            ("घर", "house"),
        ]

        for source, candidate in cases:

            with self.subTest(source=source):

                result = validate_word(
                    source,
                    candidate
                )

                self.assertNotEqual(
                    result["selected"],
                    candidate
                )

                self.assertTrue(
                    result["review_required"]
                )

    def test_invalid_candidates(self):

        for candidate in [
            "",
            None,
            123,
            "two words",
            "hello!",
            "<script>",
            "123"
        ]:

            result = validate_word(
                "किताब",
                candidate
            )

            self.assertEqual(
                result["status"],
                "invalid_candidate"
            )

    def test_unverified_refinement(self):

        result = validate_word(
            "तुम्हारी",
            "tumhari"
        )

        self.assertEqual(
            result["status"],
            "review_candidate"
        )

        self.assertTrue(
            result["review_required"]
        )

    def test_batch_validation(self):

        result = validate_refinements({
            "नहीं": "nhi",
            "रहा": "rha",
            "क्रिकेट": "kriket",
            "पानी": "water",
            "आ": "a"
        })

        self.assertEqual(result["total"], 5)
        self.assertEqual(result["protected"], 4)
        self.assertEqual(result["rejected"], 1)

        self.assertEqual(
            result["words"]["क्रिकेट"],
            "cricket"
        )

        self.assertTrue(
            result["review_required"]
        )

    def test_empty_mapping(self):

        result = validate_refinements({})

        self.assertEqual(result["total"], 0)

    def test_invalid_mapping(self):

        with self.assertRaises(ValueError):

            validate_refinements(None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
