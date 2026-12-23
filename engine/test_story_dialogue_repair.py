import unittest
from copy import deepcopy
from unittest.mock import Mock

from story_dialogue_repair_engine import repair_story_dialogue


class DialogueRepairTests(unittest.TestCase):

    def setUp(self):

        self.story = {
            "dialogue": [
                {"speaker": "A", "text": "Why are you late again?"},
                {"speaker": "B", "text": "My alarm stopped working today."},
                {"speaker": "A", "text": "Did you check the batteries?"},
                {"speaker": "B", "text": "It wanted a holiday too."},
                {"speaker": "A", "text": "Alarms cannot take a holiday."},
                {"speaker": "B", "text": "Mine joined the teachers union."}
            ]
        }

        self.punchline = self.story["dialogue"][-1]["text"]

    def repair(self, model):

        return repair_story_dialogue(
            self.story,
            "mock",
            model,
            self.punchline
        )

    def test_valid_story_unchanged(self):

        model = Mock()

        self.assertEqual(self.repair(model), self.story)

        model.assert_not_called()

    def test_long_dialogue_repair(self):

        self.story["dialogue"][1]["text"] = "word " * 15

        model = Mock(return_value={
            "text": "My alarm refused to work."
        })

        result = self.repair(model)

        self.assertEqual(
            result["dialogue"][1]["text"],
            "My alarm refused to work."
        )

    def test_short_dialogue_repair(self):

        self.story["dialogue"][1]["text"] = "Sorry"

        model = Mock(return_value={
            "text": "Sorry, my alarm stopped working."
        })

        result = self.repair(model)

        self.assertEqual(
            result["dialogue"][1]["text"],
            "Sorry, my alarm stopped working."
        )

    def test_retry_invalid_repair(self):

        self.story["dialogue"][1]["text"] = "Sorry"

        model = Mock(side_effect=[
            {"text": "Oops"},
            {"text": "My alarm stopped working today."}
        ])

        self.repair(model)

        self.assertEqual(model.call_count, 2)

    def test_repair_failure(self):

        self.story["dialogue"][1]["text"] = "Sorry"

        model = Mock(return_value={"text": "Oops"})

        with self.assertRaises(ValueError):
            self.repair(model)

    def test_punchline_mismatch(self):

        self.story["dialogue"][-1]["text"] = (
            "That was not my fault."
        )

        model = Mock()

        with self.assertRaises(ValueError):
            self.repair(model)

        model.assert_not_called()

    def test_original_story_preserved(self):

        self.story["dialogue"][1]["text"] = "Sorry"

        original = deepcopy(self.story)

        model = Mock(return_value={
            "text": "My alarm stopped working today."
        })

        self.repair(model)

        self.assertEqual(self.story, original)

    def test_valid_lines_preserved(self):

        self.story["dialogue"][1]["text"] = "Sorry"

        model = Mock(return_value={
            "text": "My alarm stopped working today."
        })

        result = self.repair(model)

        for index in (0, 2, 3, 4, 5):
            self.assertEqual(
                result["dialogue"][index],
                self.story["dialogue"][index]
            )

    def test_invalid_dialogue_count(self):

        self.story["dialogue"].pop()

        with self.assertRaises(ValueError):
            self.repair(Mock())

    def test_stale_subtitle_removed(self):

        self.story["dialogue"][1]["text"] = "Sorry"
        self.story["dialogue"][1]["subtitle_text"] = "Sorry"

        model = Mock(return_value={
            "text": "My alarm stopped working today."
        })

        result = self.repair(model)

        self.assertNotIn(
            "subtitle_text",
            result["dialogue"][1]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
