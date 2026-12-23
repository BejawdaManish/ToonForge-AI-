import unittest

from story_structure_engine import (
    build_story_structure,
    validate_story_structure
)


class StoryStructureTests(unittest.TestCase):

    def setUp(self):

        self.structure = build_story_structure()

        self.story = {
            "dialogue": [
                {
                    "speaker": beat["speaker"],
                    "text": "Example spoken dialogue"
                }
                for beat in self.structure
            ]
        }

    def test_six_beats(self):
        self.assertEqual(len(self.structure), 6)

    def test_opening_hook(self):
        self.assertEqual(self.structure[0]["beat"], "hook")

    def test_final_punchline(self):
        self.assertEqual(self.structure[-1]["beat"], "punchline")

    def test_speaker_alternation(self):
        self.assertEqual(
            [beat["speaker"] for beat in self.structure],
            ["A", "B", "A", "B", "A", "B"]
        )

    def test_valid_structure(self):
        self.assertTrue(validate_story_structure(self.story))

    def test_missing_dialogue(self):

        self.story["dialogue"].pop()

        with self.assertRaises(ValueError):
            validate_story_structure(self.story)

    def test_wrong_speaker(self):

        self.story["dialogue"][0]["speaker"] = "B"

        with self.assertRaises(ValueError):
            validate_story_structure(self.story)

    def test_empty_dialogue(self):

        self.story["dialogue"][2]["text"] = ""

        with self.assertRaises(ValueError):
            validate_story_structure(self.story)


if __name__ == "__main__":
    unittest.main(verbosity=2)
