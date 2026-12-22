import unittest

from copy import deepcopy

from subtitle_segment_timing_engine import (
    synchronize_subtitle_segments
)


class SegmentTimingTests(unittest.TestCase):

    def setUp(self):

        self.entry = {
            "index": 1,
            "speaker": "B",
            "subtitle": "sir mera project complete hai.",
            "start": 0.0,
            "end": 3.0,
            "word_level_enabled": True,
            "timestamp_reference": "episode_absolute",
            "review_required": False,
            "timed_words": []
        }

        intervals = [
            (0.0, 0.3),
            (0.9, 1.2),
            (1.2, 1.6),
            (1.9, 2.3),
            (2.3, 2.7)
        ]

        for index, (word, interval) in enumerate(
            zip(self.entry["subtitle"].split(), intervals)
        ):

            self.entry["timed_words"].append({
                "index": index,
                "subtitle_word": word,
                "start": interval[0],
                "end": interval[1]
            })

    def synchronize(self, **kwargs):

        options = {
            "fps": 30,
            "total_frames": 120
        }

        options.update(kwargs)

        return synchronize_subtitle_segments(
            self.entry,
            **options
        )

    def test_verified_mode(self):

        self.assertEqual(
            self.synchronize()["timing_mode"],
            "verified_segment_timing"
        )

    def test_segment_count(self):

        self.assertEqual(
            self.synchronize()["total_segments"], 2
        )

    def test_first_segment_start(self):

        self.assertEqual(
            self.synchronize()["segments"][0]["start"],
            0.0
        )

    def test_first_segment_end(self):

        self.assertEqual(
            self.synchronize()["segments"][0]["end"],
            0.3
        )

    def test_second_segment_start(self):

        self.assertEqual(
            self.synchronize()["segments"][1]["start"],
            0.9
        )

    def test_second_segment_end(self):

        self.assertEqual(
            self.synchronize()["segments"][1]["end"],
            2.7
        )

    def test_frame_conversion(self):

        first = self.synchronize()["segments"][0]

        self.assertEqual(first["start_frame"], 0)
        self.assertEqual(first["end_frame_exclusive"], 9)
        self.assertEqual(first["frame_count"], 9)

    def test_second_segment_frames(self):

        second = self.synchronize()["segments"][1]

        self.assertEqual(second["start_frame"], 27)
        self.assertEqual(second["end_frame_exclusive"], 81)

    def test_pause_preservation(self):

        segments = self.synchronize()["segments"]

        self.assertAlmostEqual(
            segments[1]["start"] - segments[0]["end"],
            0.6
        )

    def test_no_overlap(self):

        segments = self.synchronize()["segments"]

        self.assertLessEqual(
            segments[0]["end_frame_exclusive"],
            segments[1]["start_frame"]
        )

    def test_text_preservation(self):

        result = self.synchronize()

        self.assertEqual(
            " ".join(
                segment["text"]
                for segment in result["segments"]
            ),
            self.entry["subtitle"]
        )

    def test_word_count_preservation(self):

        result = self.synchronize()

        self.assertEqual(
            sum(
                segment["word_count"]
                for segment in result["segments"]
            ),
            5
        )

    def test_verified_segment_count(self):

        self.assertEqual(
            self.synchronize()["verified_segments"], 2
        )

    def test_visible_segments(self):

        self.assertEqual(
            self.synchronize()["visible_segments"], 2
        )

    def test_reading_speed(self):

        first = self.synchronize()["segments"][0]

        self.assertEqual(
            first["characters_per_second"], 10.0
        )

    def test_fallback_mode(self):

        self.entry["word_level_enabled"] = False

        result = self.synchronize()

        self.assertEqual(
            result["timing_mode"],
            "dialogue_level_fallback"
        )

    def test_fallback_dialogue_boundaries(self):

        self.entry["word_level_enabled"] = False

        segment = self.synchronize()["segments"][0]

        self.assertEqual(segment["start"], 0.0)
        self.assertEqual(segment["end"], 3.0)

    def test_fallback_single_segment(self):

        self.entry["word_level_enabled"] = False

        result = self.synchronize(
            max_chars_per_line=8
        )

        self.assertEqual(result["total_segments"], 1)
        self.assertEqual(result["fallback_segments"], 1)
        self.assertEqual(result["verified_segments"], 0)

    def test_fallback_invalid_layout_flag(self):

        self.entry["word_level_enabled"] = False

        result = self.synchronize(
            max_chars_per_line=8
        )

        self.assertEqual(result["invalid_layouts"], 1)
        self.assertTrue(result["review_required"])

    def test_fallback_text_preservation(self):

        self.entry["word_level_enabled"] = False

        result = self.synchronize(
            max_chars_per_line=8
        )

        self.assertEqual(
            result["segments"][0]["text"],
            self.entry["subtitle"]
        )

    def test_24_fps(self):

        result = self.synchronize(fps=24)

        self.assertEqual(
            result["segments"][0]["end_frame_exclusive"],
            8
        )

    def test_60_fps(self):

        result = self.synchronize(
            fps=60,
            total_frames=240
        )

        self.assertEqual(
            result["segments"][0]["end_frame_exclusive"],
            18
        )

    def test_invalid_fps(self):

        with self.assertRaises(ValueError):
            self.synchronize(fps=25)

    def test_invalid_total_frames(self):

        with self.assertRaises(ValueError):
            self.synchronize(total_frames=0)

    def test_video_duration_exceeded(self):

        with self.assertRaises(ValueError):
            self.synchronize(total_frames=60)

    def test_invalid_dialogue_duration(self):

        self.entry["end"] = 0

        with self.assertRaises(ValueError):
            self.synchronize()

    def test_invalid_timestamp_reference(self):

        self.entry["timestamp_reference"] = "dialogue_local"

        with self.assertRaises(ValueError):
            self.synchronize()

    def test_nonfinite_timestamp(self):

        self.entry["end"] = float("nan")

        with self.assertRaises(ValueError):
            self.synchronize()

    def test_review_preservation(self):

        self.entry["review_required"] = True

        self.assertTrue(
            self.synchronize()["review_required"]
        )

    def test_input_preservation(self):

        original = deepcopy(self.entry)

        self.synchronize()

        self.assertEqual(self.entry, original)

    def test_production_safety(self):

        result = self.synchronize()

        self.assertFalse(result["production_ready"])
        self.assertFalse(result["source_timing_modified"])

    def test_deterministic_output(self):

        self.assertEqual(
            self.synchronize(),
            self.synchronize()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
