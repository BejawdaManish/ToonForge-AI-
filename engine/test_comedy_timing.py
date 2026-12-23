import unittest

from comedy_timing_engine import (
    build_comedy_guidance,
    normalize_dialogue,
    detect_premature_punchline
)


class ComedyTimingTests(unittest.TestCase):

    def make_story(self, lines):

        return {
            "dialogue": [
                {"text": text}
                for text in lines
            ]
        }

    def test_hook_guidance(self):
        self.assertTrue(build_comedy_guidance()["hook"])

    def test_setup_guidance(self):
        self.assertTrue(build_comedy_guidance()["setup"])

    def test_escalation_guidance(self):
        self.assertTrue(build_comedy_guidance()["escalation"])

    def test_punchline_guidance(self):
        self.assertTrue(build_comedy_guidance()["punchline"])

    def test_normalization(self):
        self.assertEqual(
            normalize_dialogue("Hello, WORLD!"),
            "hello world"
        )

    def test_valid_punchline(self):

        story = self.make_story([
            "Why are you late again?",
            "I followed the traffic sign.",
            "School ahead go slow!"
        ])

        self.assertEqual(
            detect_premature_punchline(story), []
        )

    def test_repeated_punchline(self):

        story = self.make_story([
            "School ahead go slow!",
            "What do you mean?",
            "School ahead go slow!"
        ])

        self.assertTrue(
            detect_premature_punchline(story)
        )

    def test_case_and_punctuation(self):

        story = self.make_story([
            "MY ALARM WENT ON VACATION!",
            "My alarm went on vacation."
        ])

        self.assertTrue(
            detect_premature_punchline(story)
        )

    def test_empty_story(self):

        self.assertEqual(
            detect_premature_punchline(
                self.make_story([])
            ),
            []
        )

    def test_single_dialogue(self):

        self.assertEqual(
            detect_premature_punchline(
                self.make_story(["Hello my friend"])
            ),
            []
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
