import unittest
from unittest.mock import Mock

from comedy_planning_engine import generate_comedy_plan


FIRST = {
    "setup": "Student uses AI for homework",
    "conflict": "Teacher discovers the AI",
    "twist": "Student blames the computer"
}

SECOND = {
    "setup": "Student uses AI for homework",
    "conflict": "Teacher asks about the assignment",
    "twist": "The AI asks for a salary"
}

PUNCHLINES = {
    "punchlines": [
        "Even my AI wants a salary",
        "It charges extra for difficult homework",
        "Apparently homework now requires a subscription"
    ],
    "selected_index": 0
}

REPEATED = {
    "concepts": [FIRST, FIRST, FIRST],
    "selected_index": 0
}

DIVERSE = {
    "concepts": [FIRST, SECOND, FIRST],
    "selected_index": 0
}


class IntegratedConceptTests(unittest.TestCase):

    def generate(self, model):

        return generate_comedy_plan(
            prompt="Funny classroom conversation",
            model="mock",
            request_model=model,
            excluded=[FIRST]
        )

    def test_select_alternative(self):

        model = Mock(
            side_effect=[DIVERSE, PUNCHLINES]
        )

        result = self.generate(model)

        self.assertEqual(
            result["selected_concept"], SECOND
        )

        self.assertEqual(model.call_count, 2)

    def test_retry_repeated_concepts(self):

        model = Mock(
            side_effect=[
                REPEATED,
                DIVERSE,
                PUNCHLINES
            ]
        )

        result = self.generate(model)

        self.assertEqual(
            result["selected_concept"], SECOND
        )

        self.assertEqual(model.call_count, 3)

    def test_reject_all_repeated_concepts(self):

        model = Mock(
            side_effect=[REPEATED] * 3
        )

        with self.assertRaisesRegex(
            ValueError, "No diverse comedy concepts"
        ):
            self.generate(model)

        self.assertEqual(model.call_count, 3)

    def test_exclusion_feedback(self):

        model = Mock(
            side_effect=[
                REPEATED,
                DIVERSE,
                PUNCHLINES
            ]
        )

        self.generate(model)

        second_request = model.call_args_list[1].kwargs

        self.assertIn(
            "repeat rejected concepts",
            second_request["prompt"]
        )

    def test_selected_concept_used_for_punchline(self):

        model = Mock(
            side_effect=[DIVERSE, PUNCHLINES]
        )

        self.generate(model)

        punchline_request = model.call_args_list[1].kwargs

        self.assertIn(
            SECOND["twist"],
            punchline_request["prompt"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
