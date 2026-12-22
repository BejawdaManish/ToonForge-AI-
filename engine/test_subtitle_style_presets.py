import unittest

from subtitle_style_preset_engine import (
    available_subtitle_styles,
    get_subtitle_style,
    rgb_to_ass
)


class SubtitleStyleTests(unittest.TestCase):

    def test_available_styles(self):

        self.assertEqual(
            available_subtitle_styles(),
            [
                "classic",
                "karaoke",
                "speaker",
                "viral",
                "cinematic"
            ]
        )

    def test_default_style(self):

        self.assertEqual(
            get_subtitle_style()["name"],
            "classic"
        )

    def test_classic(self):

        style = get_subtitle_style("classic")

        self.assertEqual(style["font_name"], "Arial")
        self.assertFalse(style["word_highlighting"])

    def test_karaoke(self):

        style = get_subtitle_style("karaoke")

        self.assertTrue(style["word_highlighting"])
        self.assertEqual(
            style["active_color"], "#FFD740"
        )

    def test_speaker(self):

        self.assertTrue(
            get_subtitle_style("speaker")["speaker_colors"]
        )

    def test_viral(self):

        style = get_subtitle_style("viral")

        self.assertEqual(style["font_name"], "Impact")
        self.assertEqual(style["animation"], "pop")

    def test_cinematic(self):

        style = get_subtitle_style("cinematic")

        self.assertEqual(style["font_name"], "Calibri")
        self.assertEqual(style["animation"], "fade")

    def test_white_conversion(self):

        self.assertEqual(
            rgb_to_ass("#FFFFFF"),
            "&H00FFFFFF"
        )

    def test_black_conversion(self):

        self.assertEqual(
            rgb_to_ass("#000000"),
            "&H00000000"
        )

    def test_red_conversion(self):

        self.assertEqual(
            rgb_to_ass("#FF0000"),
            "&H000000FF"
        )

    def test_green_conversion(self):

        self.assertEqual(
            rgb_to_ass("#00FF00"),
            "&H0000FF00"
        )

    def test_blue_conversion(self):

        self.assertEqual(
            rgb_to_ass("#0000FF"),
            "&H00FF0000"
        )

    def test_yellow_conversion(self):

        self.assertEqual(
            rgb_to_ass("#FFD740"),
            "&H0040D7FF"
        )

    def test_lowercase_color(self):

        self.assertEqual(
            rgb_to_ass("#abcdef"),
            "&H00EFCDAB"
        )

    def test_invalid_colors(self):

        for color in [
            None,
            123,
            "",
            "red",
            "#123",
            "#GGGGGG",
            "#12345678"
        ]:

            with self.subTest(color=color):

                with self.assertRaises(ValueError):
                    rgb_to_ass(color)

    def test_invalid_style(self):

        with self.assertRaises(ValueError):
            get_subtitle_style("unknown")

    def test_invalid_style_type(self):

        with self.assertRaises(ValueError):
            get_subtitle_style(None)

    def test_invalid_language(self):

        with self.assertRaises(ValueError):
            get_subtitle_style(language="unknown")

    def test_invalid_text(self):

        with self.assertRaises(ValueError):
            get_subtitle_style(subtitle_text=None)

    def test_style_normalization(self):

        self.assertEqual(
            get_subtitle_style(" KARAOKE ")["name"],
            "karaoke"
        )

    def test_hindi_font_fallback(self):

        for name in available_subtitle_styles():

            style = get_subtitle_style(
                name,
                subtitle_text="नमस्ते दुनिया"
            )

            self.assertEqual(
                style["font_name"],
                "Nirmala UI"
            )

            self.assertTrue(style["font_fallback"])

    def test_hinglish_font_preservation(self):

        style = get_subtitle_style(
            "viral",
            subtitle_text="Sir mere papa ka gussa."
        )

        self.assertEqual(style["font_name"], "Impact")
        self.assertFalse(style["font_fallback"])

    def test_mixed_script_fallback(self):

        style = get_subtitle_style(
            "viral",
            subtitle_text="Hello दुनिया"
        )

        self.assertTrue(style["font_fallback"])

    def test_english_font(self):

        style = get_subtitle_style(
            "classic",
            language="en",
            subtitle_text="Hello world"
        )

        self.assertEqual(style["font_name"], "Arial")

    def test_reference_resolution(self):

        for name in available_subtitle_styles():

            style = get_subtitle_style(name)

            self.assertEqual(style["reference_width"], 720)
            self.assertEqual(style["reference_height"], 1280)

    def test_positive_dimensions(self):

        for name in available_subtitle_styles():

            style = get_subtitle_style(name)

            for key in [
                "font_size",
                "margin_left",
                "margin_right",
                "margin_vertical",
                "outline"
            ]:

                self.assertGreater(style[key], 0)

    def test_preset_isolation(self):

        style = get_subtitle_style("classic")

        style["font_size"] = 999

        self.assertEqual(
            get_subtitle_style("classic")["font_size"],
            42
        )

    def test_deterministic_output(self):

        self.assertEqual(
            get_subtitle_style("karaoke"),
            get_subtitle_style("karaoke")
        )

    def test_production_safety(self):

        for name in available_subtitle_styles():

            style = get_subtitle_style(name)

            self.assertFalse(style["rendered"])
            self.assertFalse(style["production_ready"])

    def test_ass_color_integrity(self):

        for name in available_subtitle_styles():

            style = get_subtitle_style(name)

            for key in [
                "primary",
                "active",
                "outline"
            ]:

                self.assertEqual(
                    style[f"{key}_ass_color"],
                    rgb_to_ass(style[f"{key}_color"])
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
