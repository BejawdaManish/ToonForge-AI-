import unittest

from copy import deepcopy

from subtitle_style_preset_engine import (
    get_subtitle_style,
    rgb_to_ass
)

from subtitle_speaker_color_engine import (
    SPEAKER_PALETTE,
    build_speaker_palette,
    resolve_speaker_style,
    build_episode_speaker_styles
)


class SpeakerColorTests(unittest.TestCase):

    def setUp(self):

        self.dialogues = [
            {
                "index": 0,
                "speaker": "A",
                "normalized_text": "Hello world"
            },
            {
                "index": 1,
                "speaker": "B",
                "normalized_text": "Sir mere papa ka gussa."
            },
            {
                "index": 2,
                "speaker": "A",
                "normalized_text": "Aisa kyon?"
            }
        ]

    def test_single_speaker(self):

        result = build_speaker_palette(["A"])

        self.assertEqual(result["speaker_count"], 1)

    def test_multiple_speakers(self):

        result = build_speaker_palette(["A", "B", "C"])

        self.assertEqual(result["speaker_count"], 3)

    def test_duplicate_speaker(self):

        result = build_speaker_palette(["A", "B", "A"])

        self.assertEqual(result["speaker_count"], 2)

    def test_speaker_order(self):

        result = build_speaker_palette(["B", "A", "C"])

        self.assertEqual(
            result["speakers"], ["B", "A", "C"]
        )

    def test_unique_colors(self):

        result = build_speaker_palette(["A", "B", "C"])

        self.assertTrue(result["unique_colors"])

    def test_first_color(self):

        result = build_speaker_palette(["A"])

        self.assertEqual(
            result["colors"]["A"]["color"],
            "#67E8F9"
        )

    def test_full_palette(self):

        speakers = [
            f"speaker_{i}"
            for i in range(11)
        ]

        result = build_speaker_palette(speakers)

        self.assertEqual(result["speaker_count"], 11)
        self.assertTrue(result["unique_colors"])

    def test_palette_overflow(self):

        with self.assertRaises(ValueError):

            build_speaker_palette([
                str(i) for i in range(12)
            ])

    def test_empty_speakers(self):

        with self.assertRaises(ValueError):
            build_speaker_palette([])

    def test_invalid_collection(self):

        with self.assertRaises(ValueError):
            build_speaker_palette("ABC")

    def test_invalid_speaker(self):

        for speaker in [None, 1, "", " ", " A"]:

            with self.subTest(speaker=speaker):

                with self.assertRaises(ValueError):
                    build_speaker_palette([speaker])

    def test_custom_color(self):

        result = build_speaker_palette(
            ["A", "B"],
            {"A": "#FF0000"}
        )

        self.assertEqual(
            result["colors"]["A"]["color"],
            "#FF0000"
        )

    def test_custom_color_normalization(self):

        result = build_speaker_palette(
            ["A"],
            {"A": "#abcdef"}
        )

        self.assertEqual(
            result["colors"]["A"]["color"],
            "#ABCDEF"
        )

    def test_duplicate_custom_colors(self):

        with self.assertRaises(ValueError):

            build_speaker_palette(
                ["A", "B"],
                {
                    "A": "#FF0000",
                    "B": "#ff0000"
                }
            )

    def test_unknown_custom_speaker(self):

        with self.assertRaises(ValueError):

            build_speaker_palette(
                ["A"],
                {"B": "#FF0000"}
            )

    def test_invalid_custom_color(self):

        with self.assertRaises(ValueError):

            build_speaker_palette(
                ["A"],
                {"A": "red"}
            )

    def test_invalid_custom_collection(self):

        with self.assertRaises(ValueError):
            build_speaker_palette(["A"], [])

    def test_reserved_color_collision(self):

        result = build_speaker_palette(
            ["A", "B"],
            {"B": SPEAKER_PALETTE[0]}
        )

        self.assertNotEqual(
            result["colors"]["A"]["color"],
            result["colors"]["B"]["color"]
        )

    def test_ass_color_conversion(self):

        result = build_speaker_palette(["A", "B"])

        for entry in result["colors"].values():

            self.assertEqual(
                entry["ass_color"],
                rgb_to_ass(entry["color"])
            )

    def test_speaker_style_enabled(self):

        style = get_subtitle_style("speaker")

        palette = build_speaker_palette(["A"])

        result = resolve_speaker_style(
            style, "A", palette
        )

        self.assertTrue(result["speaker_color_enabled"])

        self.assertEqual(
            result["primary_color"],
            "#67E8F9"
        )

    def test_classic_style_preserved(self):

        style = get_subtitle_style("classic")

        palette = build_speaker_palette(["A"])

        result = resolve_speaker_style(
            style, "A", palette
        )

        self.assertFalse(result["speaker_color_enabled"])

        self.assertEqual(
            result["primary_color"],
            "#FFFFFF"
        )

    def test_active_color_preserved(self):

        style = get_subtitle_style("speaker")

        palette = build_speaker_palette(["A"])

        result = resolve_speaker_style(
            style, "A", palette
        )

        self.assertEqual(
            result["active_color"],
            style["active_color"]
        )

    def test_unknown_speaker(self):

        with self.assertRaises(ValueError):

            resolve_speaker_style(
                get_subtitle_style("speaker"),
                "B",
                build_speaker_palette(["A"])
            )

    def test_style_preservation(self):

        style = get_subtitle_style("speaker")

        original = deepcopy(style)

        resolve_speaker_style(
            style,
            "A",
            build_speaker_palette(["A"])
        )

        self.assertEqual(style, original)

    def test_episode_integration(self):

        report = build_episode_speaker_styles(
            self.dialogues
        )

        self.assertEqual(report["status"], "PASSED")
        self.assertEqual(report["total_dialogues"], 3)
        self.assertEqual(report["total_speakers"], 2)

    def test_consistent_speaker_colors(self):

        entries = build_episode_speaker_styles(
            self.dialogues
        )["entries"]

        self.assertEqual(
            entries[0]["style"]["primary_color"],
            entries[2]["style"]["primary_color"]
        )

    def test_different_speaker_colors(self):

        entries = build_episode_speaker_styles(
            self.dialogues
        )["entries"]

        self.assertNotEqual(
            entries[0]["style"]["primary_color"],
            entries[1]["style"]["primary_color"]
        )

    def test_episode_colored_count(self):

        result = build_episode_speaker_styles(
            self.dialogues
        )

        self.assertEqual(
            result["speaker_colored_dialogues"], 3
        )

    def test_episode_classic_count(self):

        result = build_episode_speaker_styles(
            self.dialogues,
            style_name="classic"
        )

        self.assertEqual(
            result["speaker_colored_dialogues"], 0
        )

    def test_text_preservation(self):

        report = build_episode_speaker_styles(
            self.dialogues
        )

        for source, entry in zip(
            self.dialogues,
            report["entries"]
        ):

            self.assertEqual(
                source["normalized_text"],
                entry["subtitle"]
            )

    def test_invalid_dialogue_sequence(self):

        self.dialogues[1]["index"] = 99

        with self.assertRaises(ValueError):

            build_episode_speaker_styles(
                self.dialogues
            )

    def test_empty_dialogues(self):

        with self.assertRaises(ValueError):
            build_episode_speaker_styles([])

    def test_input_preservation(self):

        original = deepcopy(self.dialogues)

        build_episode_speaker_styles(self.dialogues)

        self.assertEqual(self.dialogues, original)

    def test_deterministic_output(self):

        self.assertEqual(
            build_episode_speaker_styles(self.dialogues),
            build_episode_speaker_styles(self.dialogues)
        )

    def test_production_safety(self):

        result = build_episode_speaker_styles(
            self.dialogues
        )

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["rendered"])

        for entry in result["entries"]:

            self.assertFalse(entry["production_ready"])
            self.assertFalse(
                entry["style"]["production_ready"]
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
