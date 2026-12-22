import unittest

from copy import deepcopy

from subtitle_style_preset_engine import (
    get_subtitle_style,
    rgb_to_ass
)

from subtitle_speaker_color_engine import (
    build_episode_speaker_styles
)

from subtitle_emotion_style_engine import (
    EMOTION_COLORS,
    PUNCHLINE_COLOR,
    available_subtitle_emotions,
    resolve_emotion_style,
    resolve_punchline_indices,
    build_episode_emotion_styles
)


class EmotionStyleTests(unittest.TestCase):

    def setUp(self):

        self.style = get_subtitle_style("karaoke")

        self.dialogues = [
            {
                "index": 0,
                "speaker": "A",
                "normalized_text": "Hello world"
            },
            {
                "index": 1,
                "speaker": "B",
                "normalized_text": "Kya sach mein?"
            },
            {
                "index": 2,
                "speaker": "A",
                "normalized_text": "Sir mujhe darr lag raha hai."
            }
        ]

        self.timeline = [
            {
                "index": 0,
                "speaker": "A",
                "emotion": "neutral"
            },
            {
                "index": 1,
                "speaker": "B",
                "emotion": "surprised"
            },
            {
                "index": 2,
                "speaker": "A",
                "emotion": "confused"
            }
        ]

        self.speaker_report = build_episode_speaker_styles(
            self.dialogues
        )

    def build(self, **kwargs):

        return build_episode_emotion_styles(
            self.speaker_report,
            self.timeline,
            **kwargs
        )

    def test_supported_emotions(self):

        self.assertEqual(
            set(available_subtitle_emotions()),
            {
                "neutral", "happy", "sad",
                "angry", "surprised", "confused"
            }
        )

    def test_neutral(self):

        result = resolve_emotion_style(self.style)

        self.assertEqual(
            result["primary_color"],
            self.style["primary_color"]
        )

        self.assertFalse(result["emotion_applied"])

    def test_happy(self):

        result = resolve_emotion_style(self.style, "happy")

        self.assertEqual(result["primary_color"], "#A7F3A0")

    def test_sad(self):

        result = resolve_emotion_style(self.style, "sad")

        self.assertEqual(result["primary_color"], "#93C5FD")

    def test_angry(self):

        result = resolve_emotion_style(self.style, "angry")

        self.assertEqual(result["primary_color"], "#FF7777")

    def test_surprised(self):

        result = resolve_emotion_style(self.style, "surprised")

        self.assertEqual(result["primary_color"], "#FFD740")

    def test_confused(self):

        result = resolve_emotion_style(self.style, "confused")

        self.assertEqual(result["primary_color"], "#C4B5FD")

    def test_punchline(self):

        result = resolve_emotion_style(
            self.style,
            punchline=True
        )

        self.assertTrue(result["punchline_applied"])

        self.assertEqual(
            result["primary_color"],
            PUNCHLINE_COLOR
        )

    def test_punchline_priority(self):

        result = resolve_emotion_style(
            self.style,
            emotion="angry",
            punchline=True
        )

        self.assertEqual(result["color_source"], "punchline")
        self.assertFalse(result["emotion_applied"])

    def test_emotion_disabled(self):

        result = resolve_emotion_style(
            self.style,
            emotion="happy",
            emotion_enabled=False
        )

        self.assertFalse(result["emotion_applied"])
        self.assertEqual(result["primary_color"], "#FFFFFF")

    def test_punchline_disabled(self):

        result = resolve_emotion_style(
            self.style,
            emotion="angry",
            punchline=True,
            punchline_enabled=False
        )

        self.assertFalse(result["punchline_applied"])
        self.assertTrue(result["emotion_applied"])

    def test_active_color_preservation(self):

        result = resolve_emotion_style(
            self.style,
            emotion="happy",
            punchline=True
        )

        self.assertEqual(
            result["active_color"],
            self.style["active_color"]
        )

    def test_highlighting_preservation(self):

        result = resolve_emotion_style(
            self.style,
            emotion="angry"
        )

        self.assertTrue(result["word_highlighting"])

    def test_ass_color_integrity(self):

        for emotion in EMOTION_COLORS:

            result = resolve_emotion_style(
                self.style,
                emotion
            )

            self.assertEqual(
                result["primary_ass_color"],
                rgb_to_ass(result["primary_color"])
            )

    def test_invalid_emotion(self):

        with self.assertRaises(ValueError):
            resolve_emotion_style(self.style, "fear")

    def test_invalid_emotion_type(self):

        with self.assertRaises(ValueError):
            resolve_emotion_style(self.style, None)

    def test_invalid_flag(self):

        with self.assertRaises(ValueError):

            resolve_emotion_style(
                self.style,
                punchline=1
            )

    def test_style_preservation(self):

        original = deepcopy(self.style)

        resolve_emotion_style(self.style, "happy")

        self.assertEqual(self.style, original)

    def test_default_punchline(self):

        result = resolve_punchline_indices(6)

        self.assertEqual(result["indices"], [5])

        self.assertEqual(
            result["source"],
            "final_dialogue_heuristic"
        )

    def test_explicit_punchlines(self):

        result = resolve_punchline_indices(6, [4, 1])

        self.assertEqual(result["indices"], [1, 4])
        self.assertEqual(result["source"], "explicit")

    def test_empty_explicit_punchlines(self):

        result = resolve_punchline_indices(6, [])

        self.assertEqual(result["indices"], [])

    def test_disabled_fallback(self):

        result = resolve_punchline_indices(
            6,
            final_dialogue_fallback=False
        )

        self.assertEqual(result["indices"], [])

    def test_invalid_punchline_index(self):

        for index in [-1, 6, True, 1.5]:

            with self.subTest(index=index):

                with self.assertRaises(ValueError):
                    resolve_punchline_indices(6, [index])

    def test_duplicate_punchlines(self):

        with self.assertRaises(ValueError):
            resolve_punchline_indices(6, [1, 1])

    def test_invalid_dialogue_count(self):

        with self.assertRaises(ValueError):
            resolve_punchline_indices(0)

    def test_episode_integration(self):

        result = self.build()

        self.assertEqual(result["status"], "PASSED")
        self.assertEqual(result["total_dialogues"], 3)

    def test_episode_emotion_count(self):

        self.assertEqual(
            self.build()["emotion_styled_dialogues"],
            1
        )

    def test_episode_punchline_count(self):

        self.assertEqual(
            self.build()["punchline_styled_dialogues"],
            1
        )

    def test_neutral_speaker_color(self):

        result = self.build()["entries"][0]["style"]

        self.assertEqual(result["primary_color"], "#67E8F9")
        self.assertEqual(result["color_source"], "speaker")

    def test_emotion_overrides_speaker(self):

        result = self.build()["entries"][1]["style"]

        self.assertEqual(result["color_source"], "emotion")
        self.assertEqual(result["primary_color"], "#FFD740")

    def test_explicit_episode_punchline(self):

        result = self.build(explicit_punchlines=[0])

        self.assertTrue(result["entries"][0]["punchline"])
        self.assertFalse(result["entries"][2]["punchline"])

    def test_episode_text_preservation(self):

        result = self.build()

        for original, styled in zip(
            self.dialogues,
            result["entries"]
        ):

            self.assertEqual(
                original["normalized_text"],
                styled["subtitle"]
            )

    def test_speaker_mismatch(self):

        self.timeline[1]["speaker"] = "C"

        with self.assertRaises(ValueError):
            self.build()

    def test_dialogue_sequence_mismatch(self):

        self.timeline[1]["index"] = 99

        with self.assertRaises(ValueError):
            self.build()

    def test_dialogue_count_mismatch(self):

        self.timeline.pop()

        with self.assertRaises(ValueError):
            self.build()

    def test_input_preservation(self):

        original = deepcopy((
            self.speaker_report,
            self.timeline
        ))

        self.build()

        self.assertEqual(
            (self.speaker_report, self.timeline),
            original
        )

    def test_deterministic_output(self):

        self.assertEqual(self.build(), self.build())

    def test_production_safety(self):

        result = self.build()

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["rendered"])
        self.assertFalse(result["timing_modified"])

    def test_no_false_semantic_detection(self):

        result = self.build()

        self.assertFalse(
            result["punchline_selection"]["semantic_detection"]
        )

    def test_unexpected_production_approval(self):

        self.style["production_ready"] = True

        with self.assertRaises(ValueError):
            resolve_emotion_style(self.style)


if __name__ == "__main__":
    unittest.main(verbosity=2)
