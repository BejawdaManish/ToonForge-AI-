import unittest

from copy import deepcopy

from subtitle_style_preset_engine import get_subtitle_style

from subtitle_active_word_engine import (
    build_active_word_highlighting,
    resolve_highlight_frame
)


class ActiveWordTests(unittest.TestCase):

    def setUp(self):

        self.text = "sir mere paapa ka gussa."

        self.word = {
            "index": 1,
            "speaker": "B",
            "subtitle": self.text,
            "audio_sha256": "a" * 64,
            "fps": 30,
            "total_frames": 489,
            "start_frame": 91,
            "end_frame_exclusive": 157,
            "word_level_enabled": True,
            "timing_mode": "verified_word_level",
            "frame_timing_valid": True,
            "review_required": True,
            "production_ready": False,
            "frame_words": []
        }

        boundaries = [
            (91, 111),
            (111, 123),
            (123, 134),
            (134, 139),
            (139, 150)
        ]

        for index, text in enumerate(self.text.split()):

            start, end = boundaries[index]

            self.word["frame_words"].append({
                "index": index,
                "subtitle_word": text,
                "start_frame": start,
                "end_frame_exclusive": end,
                "visible": True
            })

        self.segment = {
            "index": 1,
            "speaker": "B",
            "audio_sha256": "a" * 64,
            "normalized_text": self.text,
            "fps": 30,
            "total_frames": 489,
            "timing_mode": "verified_segment_timing",
            "review_required": True,
            "production_ready": False,
            "segments": [{
                "index": 0,
                "text": self.text,
                "formatted_text": self.text,
                "start_word": 0,
                "end_word_exclusive": 5,
                "start_frame": 91,
                "end_frame_exclusive": 150,
                "visible": True,
                "layout_valid": True,
                "review_required": True
            }]
        }

        self.style = get_subtitle_style("karaoke")

    def build(self):

        return build_active_word_highlighting(
            self.word,
            self.segment,
            self.style
        )

    def test_verified_highlighting(self):

        result = self.build()

        self.assertTrue(result["highlighting_enabled"])
        self.assertEqual(result["highlighted_words"], 5)

    def test_highlight_color(self):

        for word in self.build()["segments"][0]["highlights"]:

            self.assertEqual(word["color"], "#FFD740")
            self.assertEqual(word["ass_color"], "&H0040D7FF")

    def test_first_word(self):

        result = resolve_highlight_frame(
            self.build()["segments"][0], 91
        )

        self.assertEqual(
            result["active_word"]["word"], "sir"
        )

    def test_word_transition(self):

        segment = self.build()["segments"][0]

        self.assertEqual(
            resolve_highlight_frame(segment, 110)
            ["active_word"]["word"], "sir"
        )

        self.assertEqual(
            resolve_highlight_frame(segment, 111)
            ["active_word"]["word"], "mere"
        )

    def test_last_word(self):

        result = resolve_highlight_frame(
            self.build()["segments"][0], 149
        )

        self.assertEqual(
            result["active_word"]["word"], "gussa."
        )

    def test_before_segment(self):

        result = resolve_highlight_frame(
            self.build()["segments"][0], 90
        )

        self.assertFalse(result["visible"])
        self.assertIsNone(result["active_word"])

    def test_after_segment(self):

        result = resolve_highlight_frame(
            self.build()["segments"][0], 150
        )

        self.assertFalse(result["visible"])
        self.assertIsNone(result["active_word"])

    def test_all_frames(self):

        segment = self.build()["segments"][0]

        count = sum(
            resolve_highlight_frame(segment, frame)
            ["active_word"] is not None
            for frame in range(489)
        )

        self.assertEqual(count, 59)

    def test_classic_style(self):

        self.style = get_subtitle_style("classic")

        result = self.build()

        self.assertFalse(result["highlighting_enabled"])
        self.assertEqual(result["highlighted_words"], 0)

    def test_viral_style(self):

        self.style = get_subtitle_style("viral")

        result = self.build()

        self.assertTrue(result["highlighting_enabled"])

        self.assertEqual(
            result["segments"][0]["highlights"][0]["color"],
            "#A3FF12"
        )

    def test_unverified_fallback(self):

        self.word["word_level_enabled"] = False
        self.word["timing_mode"] = "dialogue_level_fallback"
        self.word["frame_words"] = []

        self.segment["timing_mode"] = "dialogue_level_fallback"

        result = self.build()

        self.assertEqual(result["highlighted_words"], 0)

        self.assertEqual(
            result["highlighting_mode"], "static_subtitle"
        )

    def test_fallback_no_fabricated_timing(self):

        self.word["word_level_enabled"] = False

        with self.assertRaises(ValueError):
            self.build()

    def test_text_mismatch(self):

        self.word["subtitle"] = "Wrong subtitle"

        with self.assertRaises(ValueError):
            self.build()

    def test_speaker_mismatch(self):

        self.segment["speaker"] = "A"

        with self.assertRaises(ValueError):
            self.build()

    def test_audio_identity_mismatch(self):

        self.segment["audio_sha256"] = "b" * 64

        with self.assertRaises(ValueError):
            self.build()

    def test_index_mismatch(self):

        self.segment["index"] = 99

        with self.assertRaises(ValueError):
            self.build()

    def test_fps_mismatch(self):

        self.segment["fps"] = 60

        with self.assertRaises(ValueError):
            self.build()

    def test_frame_count_mismatch(self):

        self.segment["total_frames"] = 500

        with self.assertRaises(ValueError):
            self.build()

    def test_word_count_mismatch(self):

        self.word["frame_words"].pop()

        with self.assertRaises(ValueError):
            self.build()

    def test_word_sequence_mismatch(self):

        self.word["frame_words"][1]["index"] = 99

        with self.assertRaises(ValueError):
            self.build()

    def test_word_text_mismatch(self):

        self.word["frame_words"][0]["subtitle_word"] = "wrong"

        with self.assertRaises(ValueError):
            self.build()

    def test_overlapping_words(self):

        self.word["frame_words"][1]["start_frame"] = 100

        with self.assertRaises(ValueError):
            self.build()

    def test_word_outside_segment(self):

        self.word["frame_words"][-1]["end_frame_exclusive"] = 155

        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_frame_type(self):

        self.word["frame_words"][0]["start_frame"] = 91.0

        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_visibility(self):

        self.word["frame_words"][0]["visible"] = False

        with self.assertRaises(ValueError):
            self.build()

    def test_subframe_word(self):

        word = self.word["frame_words"][0]

        word["end_frame_exclusive"] = 91
        word["visible"] = False

        self.assertEqual(
            self.build()["highlighted_words"], 4
        )

    def test_speech_gap(self):

        self.word["frame_words"][0]["end_frame_exclusive"] = 105

        segment = self.build()["segments"][0]

        result = resolve_highlight_frame(segment, 107)

        self.assertTrue(result["visible"])
        self.assertIsNone(result["active_word"])

    def test_two_line_preservation(self):

        text = "sir mere paapa\nka gussa."

        self.segment["segments"][0]["formatted_text"] = text

        result = self.build()

        self.assertEqual(
            result["segments"][0]["formatted_text"], text
        )

    def test_invalid_segment_text(self):

        self.segment["segments"][0]["formatted_text"] = "wrong"

        with self.assertRaises(ValueError):
            self.build()

    def test_incomplete_coverage(self):

        self.segment["segments"] = []

        with self.assertRaises(ValueError):
            self.build()

    def test_review_preservation(self):

        self.assertTrue(self.build()["review_required"])

    def test_input_preservation(self):

        original = deepcopy((
            self.word,
            self.segment,
            self.style
        ))

        self.build()

        self.assertEqual(
            (self.word, self.segment, self.style),
            original
        )

    def test_deterministic_output(self):

        self.assertEqual(self.build(), self.build())

    def test_invalid_frame_request(self):

        segment = self.build()["segments"][0]

        for frame in [-1, 1.5, True, None]:

            with self.subTest(frame=frame):

                with self.assertRaises(ValueError):
                    resolve_highlight_frame(segment, frame)

    def test_production_safety(self):

        result = self.build()

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["rendered"])
        self.assertFalse(result["timing_modified"])

    def test_unexpected_production_approval(self):

        self.word["production_ready"] = True

        with self.assertRaises(ValueError):
            self.build()


if __name__ == "__main__":
    unittest.main(verbosity=2)
