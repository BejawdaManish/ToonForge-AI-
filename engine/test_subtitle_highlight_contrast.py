import unittest

from copy import deepcopy

from subtitle_highlight_contrast_engine import (
    parse_rgb,
    relative_luminance,
    contrast_ratio,
    color_distance,
    evaluate_highlight_contrast,
    resolve_highlight_contrast
)

from subtitle_style_preset_engine import (
    get_subtitle_style,
    available_subtitle_styles,
    rgb_to_ass
)


class HighlightContrastTests(unittest.TestCase):

    def style(self, primary, active):

        style = get_subtitle_style("karaoke")

        style["primary_color"] = primary
        style["active_color"] = active

        style["primary_ass_color"] = rgb_to_ass(primary)
        style["active_ass_color"] = rgb_to_ass(active)

        return style

    def test_rgb(self):

        self.assertEqual(
            parse_rgb("#FFFFFF"),
            (255, 255, 255)
        )

    def test_invalid_color(self):

        for value in ("red", "#123", None, "#ZZZZZZ"):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):
                    parse_rgb(value)

    def test_black_luminance(self):

        self.assertEqual(
            relative_luminance("#000000"),
            0
        )

    def test_white_luminance(self):

        self.assertAlmostEqual(
            relative_luminance("#FFFFFF"),
            1
        )

    def test_maximum_contrast(self):

        self.assertAlmostEqual(
            contrast_ratio("#FFFFFF", "#000000"),
            21
        )

    def test_identical_contrast(self):

        self.assertEqual(
            contrast_ratio("#FFD740", "#FFD740"),
            1
        )

    def test_identical_distance(self):

        self.assertEqual(
            color_distance("#FFFFFF", "#FFFFFF"),
            0
        )

    def test_identical_color_rejected(self):

        result = evaluate_highlight_contrast(
            "#FFD740",
            "#FFD740",
            "#000000"
        )

        self.assertFalse(result["contrast_valid"])

    def test_near_identical_rejected(self):

        result = evaluate_highlight_contrast(
            "#FFD54F",
            "#FFD740",
            "#000000"
        )

        self.assertFalse(result["contrast_valid"])

    def test_dark_highlight_rejected(self):

        result = evaluate_highlight_contrast(
            "#FFFFFF",
            "#101010",
            "#000000"
        )

        self.assertFalse(result["contrast_valid"])

    def test_valid_karaoke_preserved(self):

        result = resolve_highlight_contrast(
            self.style("#FFFFFF", "#FFD740")
        )

        self.assertFalse(result["color_adjusted"])
        self.assertTrue(result["contrast"]["contrast_valid"])

    def test_punchline_collision(self):

        result = resolve_highlight_contrast(
            self.style("#FFD54F", "#FFD740")
        )

        self.assertTrue(result["color_adjusted"])
        self.assertTrue(result["contrast"]["contrast_valid"])

    def test_emotion_collision(self):

        result = resolve_highlight_contrast(
            self.style("#FFD740", "#FFD740")
        )

        self.assertTrue(result["color_adjusted"])
        self.assertTrue(result["highlighting_enabled"])

    def test_viral_collision(self):

        result = resolve_highlight_contrast(
            self.style("#A3FF12", "#A3FF12")
        )

        self.assertTrue(result["color_adjusted"])
        self.assertTrue(result["contrast"]["contrast_valid"])

    def test_primary_preserved(self):

        style = self.style("#FFD740", "#FFD740")

        result = resolve_highlight_contrast(style)

        self.assertEqual(
            result["style"]["primary_color"],
            style["primary_color"]
        )

    def test_ass_color_updated(self):

        result = resolve_highlight_contrast(
            self.style("#FFD740", "#FFD740")
        )

        self.assertEqual(
            result["style"]["active_ass_color"],
            rgb_to_ass(result["resolved_active_color"])
        )

    def test_input_preserved(self):

        style = self.style("#FFD740", "#FFD740")

        original = deepcopy(style)

        resolve_highlight_contrast(style)

        self.assertEqual(style, original)

    def test_disabled_highlighting(self):

        style = get_subtitle_style("classic")

        result = resolve_highlight_contrast(style)

        self.assertFalse(result["highlighting_enabled"])
        self.assertFalse(result["color_adjusted"])

    def test_safe_fallback(self):

        style = self.style("#FFFFFF", "#FFFFFF")

        style["outline_color"] = "#808080"

        result = resolve_highlight_contrast(style)

        self.assertFalse(result["highlighting_enabled"])
        self.assertTrue(result["fallback_required"])

    def test_deterministic_selection(self):

        style = self.style("#FFD740", "#FFD740")

        self.assertEqual(
            resolve_highlight_contrast(style),
            resolve_highlight_contrast(style)
        )

    def test_all_presets(self):

        for name in available_subtitle_styles():

            with self.subTest(style=name):

                style = get_subtitle_style(name)

                result = resolve_highlight_contrast(style)

                if result["highlighting_enabled"]:

                    self.assertTrue(
                        result["contrast"]["contrast_valid"]
                    )

    def test_production_safety(self):

        result = resolve_highlight_contrast(
            self.style("#FFD740", "#FFD740")
        )

        self.assertFalse(result["production_ready"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
