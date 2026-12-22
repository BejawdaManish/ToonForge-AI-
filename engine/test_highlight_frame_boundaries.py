import unittest

from copy import deepcopy

from subtitle_active_word_engine import (
    build_active_word_highlighting,
    resolve_highlight_frame
)

from subtitle_frame_timing_engine import (
    timestamp_to_frame
)

from subtitle_style_preset_engine import (
    get_subtitle_style
)

from subtitle_ass_render_engine import (
    build_highlighted_text,
    frame_to_ass_time,
    ass_color
)

from subtitle_highlight_identity_validator import (
    validate_highlight_identity
)


class HighlightBoundaryTests(unittest.TestCase):

    def fixture(self, fps):

        text = "Go, go go!"

        intervals = [
            (0.10, 0.40),
            (0.55, 0.80),
            (0.80, 1.10)
        ]

        frame_words = []

        for index, (word, interval) in enumerate(
            zip(text.split(), intervals)
        ):

            start = timestamp_to_frame(
                interval[0], fps
            )

            end = timestamp_to_frame(
                interval[1], fps
            )

            frame_words.append({
                "index": index,
                "subtitle_word": word,
                "start_frame": start,
                "end_frame_exclusive": end,
                "visible": end > start
            })

        word_entry = {
            "index": 0,
            "speaker": "A",
            "audio_sha256": "a" * 64,
            "subtitle": text,
            "fps": fps,
            "total_frames": fps * 2,
            "start_frame": 0,
            "end_frame_exclusive": fps * 2,
            "word_level_enabled": True,
            "frame_timing_valid": True,
            "timing_mode": "verified_word_level",
            "frame_words": frame_words,
            "review_required": False,
            "production_ready": False
        }

        segment_entry = {
            "index": 0,
            "speaker": "A",
            "audio_sha256": "a" * 64,
            "normalized_text": text,
            "fps": fps,
            "total_frames": fps * 2,
            "timing_mode": "verified_segment_timing",
            "review_required": False,
            "production_ready": False,
            "segments": [{
                "index": 0,
                "text": text,
                "formatted_text": text,
                "start_word": 0,
                "end_word_exclusive": 3,
                "start_frame": 0,
                "end_frame_exclusive": fps * 2,
                "visible": True,
                "layout_valid": True,
                "review_required": False
            }]
        }

        style = get_subtitle_style("karaoke")

        return word_entry, segment_entry, style

    def build(self, fps):

        word, segment, style = self.fixture(fps)

        report = build_active_word_highlighting(
            word, segment, style
        )

        return word, report["segments"][0], style

    def test_every_frame(self):

        for fps in (24, 30, 60):

            with self.subTest(fps=fps):

                word, segment, style = self.build(fps)

                for frame in range(fps * 2):

                    expected = [
                        item["index"]
                        for item in word["frame_words"]
                        if item["start_frame"]
                        <= frame
                        < item["end_frame_exclusive"]
                    ]

                    actual = resolve_highlight_frame(
                        segment, frame
                    )["active_word"]

                    if expected:

                        self.assertEqual(
                            actual["word_index"],
                            expected[0]
                        )

                    else:

                        self.assertIsNone(actual)

    def test_start_inclusive(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            for item in word["frame_words"]:

                active = resolve_highlight_frame(
                    segment,
                    item["start_frame"]
                )["active_word"]

                self.assertEqual(
                    active["word_index"],
                    item["index"]
                )

    def test_end_exclusive(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            for item in word["frame_words"]:

                active = resolve_highlight_frame(
                    segment,
                    item["end_frame_exclusive"]
                )["active_word"]

                if active is not None:

                    self.assertNotEqual(
                        active["word_index"],
                        item["index"]
                    )

    def test_silent_gap(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            first = word["frame_words"][0]
            second = word["frame_words"][1]

            for frame in range(
                first["end_frame_exclusive"],
                second["start_frame"]
            ):

                self.assertIsNone(
                    resolve_highlight_frame(
                        segment, frame
                    )["active_word"]
                )

    def test_repeated_word_identity(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            for index, item in enumerate(
                word["frame_words"]
            ):

                active = resolve_highlight_frame(
                    segment,
                    item["start_frame"]
                )["active_word"]

                self.assertEqual(
                    active["segment_word_index"],
                    index
                )

                self.assertEqual(
                    active["word"],
                    item["subtitle_word"]
                )

    def test_exact_repeated_ass_word(self):

        for fps in (24, 30, 60):

            word, segment, style = self.fixture(fps)

            word["subtitle"] = "go go go"

            segment["normalized_text"] = "go go go"

            segment["segments"][0]["text"] = "go go go"

            segment["segments"][0][
                "formatted_text"
            ] = "go go go"

            for item in word["frame_words"]:
                item["subtitle_word"] = "go"

            report = build_active_word_highlighting(
                word, segment, style
            )

            rendered = {
                "formatted_text": "go go go",
                "style": style,
                "highlighting": report["segments"][0]
            }

            for index, item in enumerate(
                word["frame_words"]
            ):

                tokens = ["go", "go", "go"]

                tokens[index] = (
                    r"{\1c"
                    + ass_color(style["active_color"])
                    + "}go"
                    + r"{\1c"
                    + ass_color(style["primary_color"])
                    + "}"
                )

                actual = build_highlighted_text(
                    rendered,
                    item["start_frame"]
                )

                self.assertEqual(
                    actual,
                    " ".join(tokens)
                )

    def test_subframe_word(self):

        for fps in (24, 30, 60):

            word, segment, style = self.fixture(fps)

            item = word["frame_words"][1]

            item["end_frame_exclusive"] = (
                item["start_frame"]
            )

            item["visible"] = False

            report = build_active_word_highlighting(
                word, segment, style
            )

            self.assertEqual(
                report["highlighted_words"], 2
            )

            self.assertNotIn(
                1,
                [
                    item["word_index"]
                    for item in report["segments"][0][
                        "highlights"
                    ]
                ]
            )

    def test_unverified_fallback(self):

        for fps in (24, 30, 60):

            word, segment, style = self.fixture(fps)

            word["word_level_enabled"] = False
            word["frame_words"] = []

            word["timing_mode"] = (
                "dialogue_level_fallback"
            )

            segment["timing_mode"] = (
                "dialogue_level_fallback"
            )

            report = build_active_word_highlighting(
                word, segment, style
            )

            self.assertEqual(
                report["highlighted_words"], 0
            )

    def test_outside_segment(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            result = resolve_highlight_frame(
                segment, fps * 2
            )

            self.assertFalse(result["visible"])
            self.assertIsNone(result["active_word"])

    def test_overlapping_words_rejected(self):

        for fps in (24, 30, 60):

            word, segment, style = self.fixture(fps)

            word["frame_words"][1]["start_frame"] = (
                word["frame_words"][0]["start_frame"]
            )

            with self.assertRaises(ValueError):

                build_active_word_highlighting(
                    word, segment, style
                )

    def test_input_preservation(self):

        for fps in (24, 30, 60):

            inputs = self.fixture(fps)

            original = deepcopy(inputs)

            build_active_word_highlighting(*inputs)

            self.assertEqual(inputs, original)

    def test_ass_timestamp_quantization(self):

        for fps in (24, 30, 60):

            for frame in range(fps * 10):

                timestamp = frame_to_ass_time(
                    frame, fps
                )

                hours, minutes, seconds = (
                    timestamp.split(":")
                )

                seconds, centiseconds = (
                    seconds.split(".")
                )

                ticks = (
                    int(hours) * 360000
                    + int(minutes) * 6000
                    + int(seconds) * 100
                    + int(centiseconds)
                )

                self.assertEqual(
                    ticks,
                    frame * 100 // fps
                )

                self.assertLessEqual(
                    ticks * fps,
                    frame * 100
                )

                self.assertLess(
                    frame * 100 - ticks * fps,
                    fps
                )

    def test_identity_validation(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            candidate = {
                "formatted_text": (
                    segment["formatted_text"]
                ),
                "start_frame": segment["start_frame"],
                "end_frame_exclusive": (
                    segment["end_frame_exclusive"]
                ),
                "style": style,
                "highlighting": segment,
                "animation": {
                    "highlights": deepcopy(
                        segment["highlights"]
                    )
                }
            }

            result = validate_highlight_identity(
                word, candidate
            )

            self.assertEqual(
                result["validated_words"], 3
            )

    def test_production_safety(self):

        for fps in (24, 30, 60):

            word, segment, style = self.build(fps)

            self.assertFalse(
                segment["production_ready"]
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
