import unittest

from copy import deepcopy

from subtitle_frame_timing_engine import (
    timestamp_to_frame,
    convert_subtitle_to_frames
)


class SubtitleFrameTimingTests(unittest.TestCase):

    def setUp(self):

        self.subtitle = {
            "index": 1,
            "speaker": "B",
            "source": "सर मेरे पापा का गुस्सा।",
            "subtitle": "sir mere papa ka gussa.",
            "start": 3.0283333333333333,
            "end": 5.211,
            "timestamp_reference": "episode_absolute",
            "word_level_enabled": True,
            "dialogue_level_enabled": True,
            "review_required": False,
            "timed_word_count": 5,
            "timed_words": []
        }

        boundaries = [
            3.028333,
            3.688333,
            4.068333,
            4.448333,
            4.608333,
            4.988333
        ]

        words = ["sir", "mere", "papa", "ka", "gussa."]

        for index, word in enumerate(words):

            self.subtitle["timed_words"].append({
                "index": index,
                "subtitle_word": word,
                "start": boundaries[index],
                "end": boundaries[index + 1]
            })

    def convert(self, fps=30, total_frames=489):

        return convert_subtitle_to_frames(
            self.subtitle,
            fps=fps,
            total_frames=total_frames
        )

    def test_30fps_conversion(self):

        result = self.convert()

        self.assertEqual(result["start_frame"], 91)
        self.assertEqual(result["end_frame_exclusive"], 157)
        self.assertEqual(result["frame_count"], 66)

    def test_24fps_conversion(self):

        result = self.convert(
            fps=24,
            total_frames=392
        )

        self.assertEqual(result["start_frame"], 73)
        self.assertEqual(result["end_frame_exclusive"], 126)

    def test_60fps_conversion(self):

        result = self.convert(
            fps=60,
            total_frames=978
        )

        self.assertEqual(result["start_frame"], 182)
        self.assertEqual(result["end_frame_exclusive"], 313)

    def test_zero_timestamp(self):

        self.assertEqual(timestamp_to_frame(0, 30), 0)

    def test_exact_frame_boundary(self):

        self.assertEqual(timestamp_to_frame(1.5, 30), 45)

    def test_fractional_boundary(self):

        self.assertEqual(timestamp_to_frame(0.01, 30), 1)

    def test_word_count(self):

        result = self.convert()

        self.assertEqual(result["frame_word_count"], 5)
        self.assertEqual(result["visible_word_count"], 5)

    def test_first_word_frames(self):

        word = self.convert()["frame_words"][0]

        self.assertEqual(word["start_frame"], 91)
        self.assertEqual(word["end_frame_exclusive"], 111)
        self.assertEqual(word["frame_count"], 20)

    def test_last_word_frames(self):

        word = self.convert()["frame_words"][-1]

        self.assertEqual(word["start_frame"], 139)
        self.assertEqual(word["end_frame_exclusive"], 150)

    def test_nonoverlapping_frames(self):

        words = self.convert()["frame_words"]

        for first, second in zip(words, words[1:]):

            self.assertLessEqual(
                first["end_frame_exclusive"],
                second["start_frame"]
            )

    def test_quantization_error(self):

        result = self.convert()

        for word in result["frame_words"]:

            for key in [
                "start_quantization_error",
                "end_quantization_error"
            ]:

                self.assertGreaterEqual(word[key], 0)
                self.assertLessEqual(word[key], 1 / 30)

    def test_timestamp_preservation(self):

        result = self.convert()

        for source, target in zip(
            self.subtitle["timed_words"],
            result["frame_words"]
        ):

            self.assertEqual(source["start"], target["start"])
            self.assertEqual(source["end"], target["end"])

    def test_dialogue_level_fallback(self):

        self.subtitle["word_level_enabled"] = False
        self.subtitle["timed_words"] = []
        self.subtitle["timed_word_count"] = 0
        self.subtitle["review_required"] = True

        result = self.convert()

        self.assertEqual(result["frame_words"], [])
        self.assertEqual(result["frame_count"], 66)
        self.assertTrue(result["review_required"])

    def test_subframe_word(self):

        self.subtitle["timed_words"][0]["end"] = 3.03

        result = self.convert()

        self.assertEqual(result["subframe_word_count"], 1)
        self.assertFalse(result["frame_words"][0]["visible"])
        self.assertTrue(result["review_required"])

    def test_invalid_fps(self):

        with self.assertRaises(ValueError):
            self.convert(fps=25)

    def test_invalid_total_frames(self):

        with self.assertRaises(ValueError):
            self.convert(total_frames=0)

    def test_video_duration_violation(self):

        with self.assertRaises(ValueError):
            self.convert(total_frames=100)

    def test_negative_timestamp(self):

        with self.assertRaises(ValueError):
            timestamp_to_frame(-1, 30)

    def test_nonfinite_timestamp(self):

        with self.assertRaises(ValueError):
            timestamp_to_frame(float("nan"), 30)

    def test_invalid_reference(self):

        self.subtitle["timestamp_reference"] = "dialogue_local"

        with self.assertRaises(ValueError):
            self.convert()

    def test_overlapping_words(self):

        self.subtitle["timed_words"][1]["start"] = 3.5

        with self.assertRaises(ValueError):
            self.convert()

    def test_word_outside_subtitle(self):

        self.subtitle["timed_words"][-1]["end"] = 9.0

        with self.assertRaises(ValueError):
            self.convert()

    def test_incorrect_word_count(self):

        self.subtitle["timed_word_count"] = 10

        with self.assertRaises(ValueError):
            self.convert()

    def test_input_preservation(self):

        original = deepcopy(self.subtitle)

        self.convert()

        self.assertEqual(self.subtitle, original)

    def test_production_safety(self):

        self.assertFalse(self.convert()["production_ready"])

    def test_deterministic_output(self):

        self.assertEqual(self.convert(), self.convert())


if __name__ == "__main__":
    unittest.main(verbosity=2)
