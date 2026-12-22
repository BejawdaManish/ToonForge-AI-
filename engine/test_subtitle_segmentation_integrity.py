import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from subtitle_segment_timing_engine import (
    synchronize_subtitle_segments
)

from subtitle_segmentation_integrity_validator import (
    validate_subtitle_segmentation
)


class SegmentationIntegrityTests(unittest.TestCase):

    def setUp(self):

        self.workspace = TemporaryDirectory()

        self.addCleanup(self.workspace.cleanup)

        self.audio = Path(
            self.workspace.name
        ) / "line_1.wav"

        self.audio.write_bytes(
            b"subtitle-segmentation-test-audio"
        )

        self.entry = {
            "index": 1,
            "speaker": "B",
            "subtitle": "sir mera project complete hai.",
            "start": 0.0,
            "end": 3.0,
            "word_level_enabled": True,
            "timestamp_reference": "episode_absolute",
            "review_required": False,
            "audio_sha256": audio_sha256(self.audio),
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

        self.report = self.build()

    def build(self, **kwargs):

        options = {
            "fps": 30,
            "total_frames": 120
        }

        options.update(kwargs)

        return synchronize_subtitle_segments(
            self.entry,
            **options
        )

    def validate(self, **kwargs):

        options = {
            "fps": 30,
            "total_frames": 120
        }

        options.update(kwargs)

        return validate_subtitle_segmentation(
            self.report,
            self.entry,
            self.audio,
            **options
        )

    def reject(self):

        with self.assertRaises(ValueError):
            self.validate()

    def test_valid_report(self):

        self.assertTrue(self.validate()["valid"])

    def test_segment_count(self):

        self.assertEqual(
            self.validate()["validated_segments"], 2
        )

    def test_word_coverage(self):

        self.assertEqual(
            self.validate()["validated_words"], 5
        )

    def test_audio_integrity(self):

        self.assertTrue(
            self.validate()["audio_integrity"]
        )

    def test_text_integrity(self):

        self.assertTrue(
            self.validate()["text_integrity"]
        )

    def test_layout_integrity(self):

        self.assertTrue(
            self.validate()["layout_integrity"]
        )

    def test_timing_integrity(self):

        self.assertTrue(
            self.validate()["timing_integrity"]
        )

    def test_frame_integrity(self):

        self.assertTrue(
            self.validate()["frame_integrity"]
        )

    def test_stale_audio(self):

        self.audio.write_bytes(b"changed audio")

        self.reject()

    def test_modified_fingerprint(self):

        self.report["audio_sha256"] = "0" * 64

        self.reject()

    def test_modified_source(self):

        self.report["source"] = "Changed subtitle"

        self.reject()

    def test_modified_speaker(self):

        self.report["speaker"] = "A"

        self.reject()

    def test_modified_index(self):

        self.report["index"] = 99

        self.reject()

    def test_modified_segment_text(self):

        self.report["segments"][0]["text"] = "hello"

        self.reject()

    def test_modified_layout(self):

        self.report["segments"][0]["layout"]["lines"] = [
            "changed"
        ]

        self.reject()

    def test_modified_formatted_text(self):

        self.report["segments"][0]["formatted_text"] = (
            "changed"
        )

        self.reject()

    def test_modified_start(self):

        self.report["segments"][0]["start"] = 0.1

        self.reject()

    def test_modified_end(self):

        self.report["segments"][0]["end"] = 0.8

        self.reject()

    def test_modified_start_frame(self):

        self.report["segments"][0]["start_frame"] = 2

        self.reject()

    def test_modified_end_frame(self):

        self.report["segments"][0]["end_frame_exclusive"] = 15

        self.reject()

    def test_modified_frame_count(self):

        self.report["segments"][0]["frame_count"] = 999

        self.reject()

    def test_modified_word_boundaries(self):

        self.report["segments"][0]["end_word_exclusive"] = 2

        self.reject()

    def test_missing_segment(self):

        self.report["segments"].pop()

        self.reject()

    def test_duplicate_segment(self):

        self.report["segments"].append(
            deepcopy(self.report["segments"][0])
        )

        self.reject()

    def test_modified_reading_speed(self):

        self.report["segments"][0]["characters_per_second"] = 1

        self.reject()

    def test_false_production_approval(self):

        self.report["production_ready"] = True

        self.reject()

    def test_false_segment_approval(self):

        self.report["segments"][0]["production_ready"] = True

        self.reject()

    def test_boolean_frame_index(self):

        self.report["segments"][0]["start_frame"] = False

        self.reject()

    def test_nonfinite_timestamp(self):

        self.report["segments"][0]["start"] = float("nan")

        self.reject()

    def test_missing_report_field(self):

        del self.report["timing_mode"]

        self.reject()

    def test_unexpected_report_field(self):

        self.report["unexpected"] = True

        self.reject()

    def test_valid_fallback(self):

        self.entry["word_level_enabled"] = False

        self.report = self.build()

        result = self.validate()

        self.assertEqual(result["fallback_segments"], 1)
        self.assertTrue(result["review_required"])

    def test_fallback_invalid_layout(self):

        self.entry["word_level_enabled"] = False

        self.report = self.build(
            max_chars_per_line=8
        )

        result = self.validate(
            max_chars_per_line=8
        )

        self.assertEqual(result["invalid_layouts"], 1)
        self.assertTrue(result["review_required"])

    def test_fabricated_fallback_timing(self):

        self.entry["word_level_enabled"] = False

        self.report = self.build()

        self.report["segments"][0]["end"] = 2.0

        self.reject()

    def test_24_fps(self):

        self.report = self.build(fps=24)

        self.assertTrue(
            self.validate(fps=24)["valid"]
        )

    def test_60_fps(self):

        self.report = self.build(
            fps=60,
            total_frames=240
        )

        self.assertTrue(
            self.validate(
                fps=60,
                total_frames=240
            )["valid"]
        )

    def test_input_preservation(self):

        original_entry = deepcopy(self.entry)
        original_report = deepcopy(self.report)

        self.validate()

        self.assertEqual(self.entry, original_entry)
        self.assertEqual(self.report, original_report)

    def test_audio_preservation(self):

        original = audio_sha256(self.audio)

        self.validate()

        self.assertEqual(
            audio_sha256(self.audio),
            original
        )

    def test_production_safety(self):

        self.assertFalse(
            self.validate()["production_ready"]
        )

    def test_deterministic_output(self):

        self.assertEqual(
            self.validate(),
            self.validate()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
