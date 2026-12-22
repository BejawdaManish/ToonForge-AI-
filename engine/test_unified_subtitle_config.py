import unittest

from copy import deepcopy

from unified_subtitle_config_engine import (
    resolve_subtitle_configuration
)

from subtitle_style_preset_engine import (
    available_subtitle_styles
)


class SubtitleConfigTests(unittest.TestCase):

    def story(self, manual=False):

        result = {
            "title": "Test Story",
            "dialogue": [
                {
                    "speaker": "A",
                    "text": "Hello",
                    "emotion": "neutral"
                },
                {
                    "speaker": "B",
                    "text": "Welcome",
                    "emotion": "happy"
                }
            ]
        }

        if manual:

            result["dialogue"][0]["subtitle_text"] = "Hello"

            result["dialogue"][1]["subtitle_text"] = "Welcome"

        return result

    def resolve(self, language="hi", manual=False, **kwargs):

        return resolve_subtitle_configuration(
            self.story(manual),
            language,
            **kwargs
        )

    def test_english_auto(self):

        result = self.resolve(language="en")

        self.assertEqual(
            result["subtitle_mode"], "english"
        )

    def test_hindi_auto(self):

        result = self.resolve()

        self.assertEqual(
            result["subtitle_mode"], "hindi"
        )

    def test_hinglish_auto(self):

        result = self.resolve(manual=True)

        self.assertEqual(
            result["subtitle_mode"], "hinglish"
        )

    def test_explicit_english(self):

        result = self.resolve(
            language="en",
            mode="english"
        )

        self.assertEqual(
            result["subtitle_mode"], "english"
        )

    def test_explicit_hindi(self):

        result = self.resolve(mode="hindi")

        self.assertEqual(
            result["subtitle_mode"], "hindi"
        )

    def test_explicit_hinglish(self):

        result = self.resolve(mode="hinglish")

        self.assertEqual(
            result["automatic_subtitles_required"], 2
        )

    def test_manual_priority(self):

        result = self.resolve(manual=True)

        self.assertEqual(result["manual_subtitles"], 2)

        self.assertEqual(
            result["automatic_subtitles_required"], 0
        )

    def test_partial_manual_subtitles(self):

        story = self.story()

        story["dialogue"][0]["subtitle_text"] = "Hello"

        result = resolve_subtitle_configuration(
            story, "hi"
        )

        self.assertEqual(result["subtitle_mode"], "hinglish")

        self.assertEqual(result["manual_subtitles"], 1)

        self.assertEqual(
            result["automatic_subtitles_required"], 1
        )

    def test_automatic_transliteration(self):

        result = self.resolve(mode="hinglish")

        self.assertTrue(
            result["automatic_transliteration_required"]
        )

    def test_no_unnecessary_transliteration(self):

        result = self.resolve(manual=True)

        self.assertFalse(
            result["automatic_transliteration_required"]
        )

    def test_all_styles(self):

        for style in available_subtitle_styles():

            result = self.resolve(style=style)

            self.assertEqual(result["style"], style)

    def test_vertical_support(self):

        result = self.resolve()

        self.assertTrue(result["vertical"])

        self.assertTrue(
            result["unified_pipeline_supported"]
        )

    def test_horizontal_legacy(self):

        result = self.resolve(
            width=1280,
            height=720
        )

        self.assertTrue(result["horizontal"])

        self.assertTrue(
            result["legacy_pipeline_required"]
        )

    def test_full_hd_vertical(self):

        result = self.resolve(
            width=1080,
            height=1920
        )

        self.assertTrue(result["vertical"])

    def test_frame_rates(self):

        for fps in (24, 30, 60):

            result = self.resolve(fps=fps)

            self.assertEqual(result["fps"], fps)

            self.assertEqual(
                result["unified_pipeline_supported"],
                fps == 30
            )

    def test_invalid_language(self):

        with self.assertRaises(ValueError):
            self.resolve(language="fr")

    def test_invalid_mode(self):

        with self.assertRaises(ValueError):
            self.resolve(mode="unknown")

    def test_invalid_style(self):

        with self.assertRaises(ValueError):
            self.resolve(style="unknown")

    def test_invalid_fps(self):

        with self.assertRaises(ValueError):
            self.resolve(fps=25)

    def test_invalid_resolution(self):

        with self.assertRaises(ValueError):
            self.resolve(width=0)

    def test_invalid_aspect_ratio(self):

        with self.assertRaises(ValueError):
            self.resolve(width=720, height=720)

    def test_english_mode_mismatch(self):

        with self.assertRaises(ValueError):
            self.resolve(
                language="en",
                mode="hinglish"
            )

    def test_hindi_mode_mismatch(self):

        with self.assertRaises(ValueError):
            self.resolve(mode="english")

    def test_manual_mode_conflict(self):

        with self.assertRaises(ValueError):
            self.resolve(
                manual=True,
                mode="hindi"
            )

    def test_invalid_manual_subtitle(self):

        story = self.story()

        story["dialogue"][0]["subtitle_text"] = ""

        with self.assertRaises(ValueError):

            resolve_subtitle_configuration(
                story, "hi"
            )

    def test_empty_story(self):

        with self.assertRaises(ValueError):

            resolve_subtitle_configuration(
                {"dialogue": []}, "hi"
            )

    def test_invalid_styling_flag(self):

        with self.assertRaises(ValueError):
            self.resolve(emotion_enabled="yes")

    def test_input_preservation(self):

        story = self.story(manual=True)

        original = deepcopy(story)

        resolve_subtitle_configuration(
            story, "hi"
        )

        self.assertEqual(story, original)

    def test_deterministic_configuration(self):

        self.assertEqual(
            self.resolve(),
            self.resolve()
        )

    def test_production_safety(self):

        result = self.resolve()

        self.assertFalse(result["production_ready"])

        self.assertFalse(
            result["word_highlighting_allowed"]
        )

        self.assertTrue(
            result["verified_timing_required"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
