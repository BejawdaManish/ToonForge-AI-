import unittest

from copy import deepcopy

from subtitle_style_preset_engine import get_subtitle_style

from subtitle_animation_effect_engine import (
    build_subtitle_animation,
    evaluate_subtitle_animation
)


class SubtitleAnimationTests(unittest.TestCase):

    def setUp(self):

        self.segment = {
            "index": 0,
            "formatted_text": "sir mere paapa ka gussa.",
            "start_frame": 91,
            "end_frame_exclusive": 150,
            "layout_valid": True,
            "review_required": False,
            "production_ready": False,
            "highlights": [{
                "word": "sir",
                "start_frame": 91,
                "end_frame_exclusive": 111
            }]
        }

    def build(self, name="viral", fps=30):

        return build_subtitle_animation(
            self.segment,
            get_subtitle_style(name),
            fps
        )

    def test_classic(self):
        self.assertEqual(self.build("classic")["animation"], "none")

    def test_speaker(self):
        self.assertEqual(self.build("speaker")["animation"], "none")

    def test_karaoke(self):
        self.assertEqual(self.build("karaoke")["animation"], "none")

    def test_viral(self):
        self.assertEqual(self.build()["animation"], "pop")

    def test_cinematic(self):
        self.assertEqual(self.build("cinematic")["animation"], "fade")

    def test_pop_keyframe_count(self):
        self.assertEqual(self.build()["keyframe_count"], 3)

    def test_fade_keyframe_count(self):
        self.assertEqual(self.build("cinematic")["keyframe_count"], 4)

    def test_pop_start(self):
        self.assertEqual(
            evaluate_subtitle_animation(self.build(), 91)["scale"],
            85.0
        )

    def test_pop_peak(self):
        self.assertEqual(
            evaluate_subtitle_animation(self.build(), 94)["scale"],
            115.0
        )

    def test_pop_settle(self):
        self.assertEqual(
            evaluate_subtitle_animation(self.build(), 97)["scale"],
            100.0
        )

    def test_pop_final(self):
        self.assertEqual(
            evaluate_subtitle_animation(self.build(), 149)["scale"],
            100.0
        )

    def test_pop_interpolation(self):
        value = evaluate_subtitle_animation(self.build(), 92)
        self.assertEqual(value["scale"], 95.0)

    def test_fade_start(self):
        value = evaluate_subtitle_animation(self.build("cinematic"), 91)
        self.assertEqual(value["opacity"], 0.0)

    def test_fade_middle(self):
        value = evaluate_subtitle_animation(self.build("cinematic"), 120)
        self.assertEqual(value["opacity"], 1.0)

    def test_fade_end(self):
        value = evaluate_subtitle_animation(self.build("cinematic"), 149)
        self.assertEqual(value["opacity"], 0.0)

    def test_before_segment(self):
        self.assertFalse(
            evaluate_subtitle_animation(self.build(), 90)["visible"]
        )

    def test_after_segment(self):
        self.assertFalse(
            evaluate_subtitle_animation(self.build(), 150)["visible"]
        )

    def test_short_pop_fallback(self):
        self.segment["end_frame_exclusive"] = 95
        self.assertEqual(self.build()["animation"], "none")

    def test_short_fade_fallback(self):
        self.segment["end_frame_exclusive"] = 95
        self.assertEqual(self.build("cinematic")["animation"], "none")

    def test_zero_frame_segment(self):
        self.segment["end_frame_exclusive"] = 91
        self.assertEqual(self.build()["keyframe_count"], 0)

    def test_invalid_layout(self):
        self.segment["layout_valid"] = False
        self.assertEqual(self.build()["animation"], "none")

    def test_invalid_fps(self):
        for fps in [0, 25, 30.0, True]:
            with self.subTest(fps=fps):
                with self.assertRaises(ValueError):
                    self.build(fps=fps)

    def test_invalid_boundaries(self):
        self.segment["end_frame_exclusive"] = 90
        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_frame_type(self):
        self.segment["start_frame"] = 91.0
        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_animation(self):
        style = get_subtitle_style()
        style["animation"] = "unknown"
        with self.assertRaises(ValueError):
            build_subtitle_animation(self.segment, style)

    def test_invalid_frame_request(self):
        for frame in [-1, True, 91.5, None]:
            with self.subTest(frame=frame):
                with self.assertRaises(ValueError):
                    evaluate_subtitle_animation(self.build(), frame)

    def test_text_preservation(self):
        self.assertEqual(
            self.build()["formatted_text"],
            self.segment["formatted_text"]
        )

    def test_two_line_preservation(self):
        self.segment["formatted_text"] = "sir mere paapa\nka gussa."
        self.assertEqual(
            self.build()["formatted_text"],
            self.segment["formatted_text"]
        )

    def test_timing_preservation(self):
        result = self.build()
        self.assertEqual(result["start_frame"], 91)
        self.assertEqual(result["end_frame_exclusive"], 150)
        self.assertFalse(result["timing_modified"])

    def test_highlight_preservation(self):
        self.assertEqual(
            self.build()["highlights"],
            self.segment["highlights"]
        )

    def test_input_preservation(self):
        original = deepcopy(self.segment)
        self.build()
        self.assertEqual(self.segment, original)

    def test_deterministic_output(self):
        self.assertEqual(self.build(), self.build())

    def test_review_preservation(self):
        self.segment["review_required"] = True
        self.assertTrue(self.build()["review_required"])

    def test_supported_frame_rates(self):
        for fps in [24, 30, 60]:
            for style in ["viral", "cinematic"]:
                with self.subTest(fps=fps, style=style):
                    result = self.build(style, fps)
                    self.assertTrue(result["animation_enabled"])

    def test_all_frame_values(self):
        for fps in [24, 30, 60]:
            for style in ["viral", "cinematic", "classic"]:
                result = self.build(style, fps)
                for frame in range(91, 150):
                    value = evaluate_subtitle_animation(result, frame)
                    self.assertTrue(value["visible"])
                    self.assertTrue(85 <= value["scale"] <= 115)
                    self.assertTrue(0 <= value["opacity"] <= 1)

    def test_minimum_duration_boundaries(self):
        for fps in [24, 30, 60]:
            self.segment["end_frame_exclusive"] = 91 + fps // 2
            for style in ["viral", "cinematic"]:
                result = self.build(style, fps)
                self.assertTrue(result["animation_enabled"])

    def test_production_safety(self):
        result = self.build()
        self.assertFalse(result["production_ready"])
        self.assertFalse(result["rendered"])

    def test_unexpected_approval(self):
        self.segment["production_ready"] = True
        with self.assertRaises(ValueError):
            self.build()


if __name__ == "__main__":
    unittest.main(verbosity=2)
