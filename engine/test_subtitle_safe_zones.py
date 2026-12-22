import unittest

from copy import deepcopy

from subtitle_style_preset_engine import get_subtitle_style

from subtitle_safe_zone_engine import (
    build_vertical_safe_zone,
    resolve_font_file,
    measure_subtitle_bounds,
    fit_subtitle_to_safe_zone
)


class SafeZoneTests(unittest.TestCase):

    def setUp(self):

        self.segment = {
            "index": 0,
            "formatted_text": "sir mere paapa ka gussa.",
            "start_frame": 91,
            "end_frame_exclusive": 150,
            "layout_valid": True,
            "review_required": False,
            "production_ready": False
        }

        self.style = get_subtitle_style("viral")

    def fit(self, **kwargs):

        return fit_subtitle_to_safe_zone(
            self.segment,
            self.style,
            **kwargs
        )

    def test_720_resolution(self):
        zone = build_vertical_safe_zone()
        self.assertEqual(zone["safe_width"], 540)
        self.assertEqual(zone["safe_height"], 880)

    def test_1080_resolution(self):
        zone = build_vertical_safe_zone(1080, 1920)
        self.assertEqual(zone["safe_width"], 810)

    def test_left_margin(self):
        self.assertEqual(
            build_vertical_safe_zone()["left_margin"], 60
        )

    def test_right_margin(self):
        self.assertEqual(
            build_vertical_safe_zone()["right_margin"], 120
        )

    def test_top_margin(self):
        self.assertEqual(
            build_vertical_safe_zone()["top_margin"], 140
        )

    def test_bottom_margin(self):
        self.assertEqual(
            build_vertical_safe_zone()["bottom_margin"], 260
        )

    def test_center_position(self):
        self.assertEqual(
            build_vertical_safe_zone()["center_x"], 330
        )

    def test_bottom_anchor(self):
        self.assertEqual(
            build_vertical_safe_zone()["anchor_y"], 1008
        )

    def test_invalid_aspect_ratio(self):
        with self.assertRaises(ValueError):
            build_vertical_safe_zone(1280, 720)

    def test_invalid_resolution(self):
        for width, height in [(0, 0), (-720, 1280), (720.0, 1280)]:
            with self.subTest(width=width, height=height):
                with self.assertRaises(ValueError):
                    build_vertical_safe_zone(width, height)

    def test_font_resolution(self):
        self.assertTrue(resolve_font_file(self.style).is_file())

    def test_all_latin_preset_fonts(self):
        for name in ["classic", "karaoke", "speaker", "viral", "cinematic"]:
            with self.subTest(style=name):
                self.assertTrue(
                    resolve_font_file(get_subtitle_style(name)).is_file()
                )

    def test_missing_font(self):
        with self.assertRaises(FileNotFoundError):
            resolve_font_file(self.style, "missing_font_directory")

    def test_unsupported_font(self):
        self.style["font_name"] = "Unknown Font"
        with self.assertRaises(ValueError):
            resolve_font_file(self.style)

    def test_measurement(self):
        result = measure_subtitle_bounds(
            self.segment["formatted_text"],
            resolve_font_file(self.style),
            52
        )
        self.assertGreater(result["measured_width"], 0)
        self.assertGreater(result["measured_height"], 0)

    def test_pop_measurement(self):
        font = resolve_font_file(self.style)
        text = self.segment["formatted_text"]
        normal = measure_subtitle_bounds(text, font, 52)
        pop = measure_subtitle_bounds(
            text, font, 52, maximum_scale=1.15
        )
        self.assertGreater(
            pop["measured_width"],
            normal["measured_width"]
        )

    def test_outline_measurement(self):
        font = resolve_font_file(self.style)
        text = self.segment["formatted_text"]
        normal = measure_subtitle_bounds(text, font, 52)
        outlined = measure_subtitle_bounds(
            text, font, 52, outline=4, shadow=2
        )
        self.assertGreater(
            outlined["measured_width"],
            normal["measured_width"]
        )

    def test_automatic_font_reduction(self):
        result = self.fit()
        self.assertTrue(result["font_reduced"])
        self.assertTrue(result["layout_valid"])

    def test_safe_width(self):
        result = self.fit()
        self.assertLessEqual(
            result["measurements"]["measured_width"], 540
        )

    def test_safe_bounds(self):
        result = self.fit()
        self.assertTrue(result["inside_safe_zone"])

    def test_minimum_font_size(self):
        self.segment["formatted_text"] = "W" * 100
        result = self.fit()
        self.assertEqual(result["selected_font_size"], 28)
        self.assertFalse(result["layout_valid"])
        self.assertTrue(result["review_required"])

    def test_short_text(self):
        self.segment["formatted_text"] = "Hello!"
        result = self.fit()
        self.assertFalse(result["font_reduced"])

    def test_two_line_layout(self):
        self.segment["formatted_text"] = (
            "bataao duniya mein\nsabase tej kya hai?"
        )
        result = self.fit()
        self.assertEqual(result["measurements"]["line_count"], 2)
        self.assertTrue(result["layout_valid"])

    def test_three_line_rejection(self):
        self.segment["formatted_text"] = "One\nTwo\nThree"
        result = self.fit()
        self.assertFalse(result["layout_valid"])

    def test_invalid_upstream_layout(self):
        self.segment["layout_valid"] = False
        self.assertFalse(self.fit()["layout_valid"])

    def test_1080_fitting(self):
        result = self.fit(width=1080, height=1920)
        self.assertTrue(result["layout_valid"])
        self.assertEqual(result["original_font_size"], 78)

    def test_static_scale(self):
        self.style = get_subtitle_style("classic")
        self.assertEqual(
            self.fit()["measurements"]["maximum_scale"], 1.0
        )

    def test_viral_scale(self):
        self.assertEqual(
            self.fit()["measurements"]["maximum_scale"], 1.15
        )

    def test_text_preservation(self):
        self.assertEqual(
            self.fit()["formatted_text"],
            self.segment["formatted_text"]
        )

    def test_timing_preservation(self):
        result = self.fit()
        self.assertEqual(result["start_frame"], 91)
        self.assertEqual(result["end_frame_exclusive"], 150)
        self.assertFalse(result["timing_modified"])

    def test_style_preservation(self):
        original = deepcopy(self.style)
        self.fit()
        self.assertEqual(self.style, original)

    def test_segment_preservation(self):
        original = deepcopy(self.segment)
        self.fit()
        self.assertEqual(self.segment, original)

    def test_review_preservation(self):
        self.segment["review_required"] = True
        self.assertTrue(self.fit()["review_required"])

    def test_invalid_minimum_size(self):
        for size in [0, -1, 28.5, 100]:
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    self.fit(minimum_font_size=size)

    def test_deterministic_output(self):
        self.assertEqual(self.fit(), self.fit())

    def test_production_safety(self):
        result = self.fit()
        self.assertFalse(result["production_ready"])
        self.assertFalse(result["render_verified"])

    def test_unexpected_approval(self):
        self.style["production_ready"] = True
        with self.assertRaises(ValueError):
            self.fit()

    def test_position_configuration(self):
        result = self.fit()["style"]
        self.assertEqual(result["position_x"], 330)
        self.assertEqual(result["position_y"], 1008)
        self.assertEqual(result["alignment"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
