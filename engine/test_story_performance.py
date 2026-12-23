import unittest

from production_story_engine import (
    EMOTIONS,
    ACTIONS,
    CAMERAS
)

from story_structure_engine import build_story_structure

from story_performance_engine import build_performance_guidance


class StoryPerformanceTests(unittest.TestCase):

    def setUp(self):
        self.guidance = build_performance_guidance()

    def test_supported_emotions(self):
        self.assertEqual(
            set(self.guidance["emotions"]),
            set(EMOTIONS)
        )

    def test_supported_actions(self):
        self.assertEqual(
            set(self.guidance["actions"]),
            set(ACTIONS)
        )

    def test_supported_cameras(self):
        self.assertEqual(
            set(self.guidance["cameras"]),
            set(CAMERAS)
        )

    def test_all_narrative_beats(self):
        expected = {
            item["beat"]
            for item in build_story_structure()
        }

        self.assertEqual(
            set(self.guidance["narrative_guidance"]),
            expected
        )

    def test_emotion_descriptions(self):
        for description in self.guidance["emotions"].values():
            self.assertTrue(description.strip())

    def test_action_descriptions(self):
        for description in self.guidance["actions"].values():
            self.assertTrue(description.strip())

    def test_camera_descriptions(self):
        for description in self.guidance["cameras"].values():
            self.assertTrue(description.strip())

    def test_performance_rules(self):
        self.assertTrue(self.guidance["rules"])

    def test_punchline_guidance(self):
        self.assertTrue(
            self.guidance["narrative_guidance"]["punchline"]
        )

    def test_independent_guidance(self):
        first = build_performance_guidance()
        first["emotions"].clear()
        second = build_performance_guidance()
        self.assertEqual(len(second["emotions"]), 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
