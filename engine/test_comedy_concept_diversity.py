import unittest

from comedy_concept_diversity_engine import (
    normalize_text,
    concept_similarity,
    is_repeated_concept,
    select_diverse_concept
)


class ConceptDiversityTests(unittest.TestCase):

    def setUp(self):

        self.first = {
            "setup": "Student uses AI for homework",
            "conflict": "Teacher discovers the AI",
            "twist": "Student blames the computer"
        }

        self.second = {
            "setup": "Student uses AI for homework",
            "conflict": "Teacher demands an explanation",
            "twist": "The AI asks for a salary"
        }

    def test_normalization(self):
        self.assertEqual(
            normalize_text("Hello, WORLD!"),
            "hello world"
        )

    def test_identical_concept(self):
        self.assertEqual(
            concept_similarity(self.first, self.first),
            1.0
        )

    def test_repeated_concept(self):
        self.assertTrue(
            is_repeated_concept(self.first, [self.first])
        )

    def test_different_twist(self):
        self.assertFalse(
            is_repeated_concept(self.second, [self.first])
        )

    def test_no_exclusions(self):
        self.assertFalse(
            is_repeated_concept(self.first, [])
        )

    def test_preferred_concept(self):
        self.assertEqual(
            select_diverse_concept(
                [self.first, self.second], 0, []
            ),
            self.first
        )

    def test_alternative_selection(self):
        self.assertEqual(
            select_diverse_concept(
                [self.first, self.second], 0, [self.first]
            ),
            self.second
        )

    def test_all_concepts_repeated(self):
        with self.assertRaises(ValueError):
            select_diverse_concept(
                [self.first, self.first], 0, [self.first]
            )

    def test_invalid_index(self):
        with self.assertRaises(ValueError):
            select_diverse_concept([self.first], 5, [])

    def test_empty_concepts(self):
        with self.assertRaises(ValueError):
            select_diverse_concept([], 0, [])

    def test_invalid_concept(self):
        with self.assertRaises(ValueError):
            select_diverse_concept([{}], 0, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
