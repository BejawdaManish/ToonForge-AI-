import unittest

from natural_dialogue_engine import build_dialogue_guidance


class NaturalDialogueTests(unittest.TestCase):

    def setUp(self):
        self.guidance = build_dialogue_guidance()

    def test_speaking_style(self):
        self.assertTrue(self.guidance["speaking_style"])

    def test_conversation_flow(self):
        self.assertTrue(self.guidance["conversation_flow"])

    def test_performance_guidance(self):
        self.assertTrue(self.guidance["performance"])

    def test_dialogue_count(self):
        self.assertEqual(
            self.guidance["constraints"]["dialogue_count"], 6
        )

    def test_minimum_words(self):
        self.assertEqual(
            self.guidance["constraints"]["minimum_words"], 3
        )

    def test_maximum_words(self):
        self.assertEqual(
            self.guidance["constraints"]["maximum_words"], 12
        )

    def test_total_words(self):
        self.assertEqual(
            self.guidance["constraints"]["maximum_total_words"], 60
        )

    def test_independent_guidance(self):
        first = build_dialogue_guidance()
        first["speaking_style"].clear()
        second = build_dialogue_guidance()
        self.assertTrue(second["speaking_style"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
