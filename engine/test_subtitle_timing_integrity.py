import unittest
import tempfile

from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from subtitle_timing_fallback_engine import (
    resolve_subtitle_timing
)

from subtitle_frame_timing_engine import (
    convert_subtitle_to_frames
)

from subtitle_timing_integrity_validator import (
    validate_subtitle_timing
)


class TimingIntegrityTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.audio = Path(self.temp.name) / "line_1.wav"
        self.audio.write_bytes(b"test-audio-fingerprint")

        self.dialogue = {
            "index": 1,
            "speaker": "B",
            "expected": "सर मेरे पापा का गुस्सा।",
            "transcribed": "सर मेरे पापा का गुस्सा",
            "status": "EXACT_MATCH",
            "exact_match": True,
            "review_required": False,
            "audio_identity_verified": True,
            "alignment_valid": True,
            "word_level_timing_eligible": True,
            "timestamp_reference": "episode_absolute",
            "audio_sha256": audio_sha256(self.audio),
            "dialogue_start": 3.0,
            "dialogue_end": 5.2,
            "word_timestamps": []
        }

        words = ["सर", "मेरे", "पापा", "का", "गुस्सा"]

        for index, word in enumerate(words):

            self.dialogue["word_timestamps"].append({
                "index": index,
                "word": word,
                "start": round(3.0 + index * 0.4, 6),
                "end": round(3.4 + index * 0.4, 6),
                "probability": 0.95
            })

        self.report = self.build_report()

    def build_report(self, fps=30, total_frames=489):

        return convert_subtitle_to_frames(
            resolve_subtitle_timing(self.dialogue),
            fps=fps,
            total_frames=total_frames
        )

    def validate(self, fps=30, total_frames=489):

        return validate_subtitle_timing(
            self.report,
            self.dialogue,
            self.audio,
            fps,
            total_frames
        )

    def test_valid_report(self):

        result = self.validate()

        self.assertTrue(result["valid"])
        self.assertEqual(result["validated_words"], 5)

    def test_audio_integrity(self):

        self.assertTrue(self.validate()["audio_integrity"])

    def test_text_integrity(self):

        self.assertTrue(self.validate()["text_integrity"])

    def test_frame_integrity(self):

        self.assertTrue(self.validate()["frame_integrity"])

    def test_stale_audio(self):

        self.audio.write_bytes(b"modified-audio")

        with self.assertRaises(ValueError):
            self.validate()

    def test_missing_audio(self):

        self.audio.unlink()

        with self.assertRaises((ValueError, FileNotFoundError)):
            self.validate()

    def test_fingerprint_mismatch(self):

        self.report["audio_sha256"] = "b" * 64

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_subtitle(self):

        self.report["subtitle"] = "incorrect subtitle"

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_source(self):

        self.report["source"] = "incorrect source"

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_speaker(self):

        self.report["speaker"] = "C"

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_index(self):

        self.report["index"] = 99

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_start_frame(self):

        self.report["start_frame"] += 1

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_end_frame(self):

        self.report["end_frame_exclusive"] += 1

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_word_timestamp(self):

        self.report["frame_words"][0]["start"] += 0.1

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_word_text(self):

        self.report["frame_words"][0]["subtitle_word"] = "wrong"

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_word_frame(self):

        self.report["frame_words"][0]["start_frame"] += 1

        with self.assertRaises(ValueError):
            self.validate()

    def test_missing_word(self):

        self.report["frame_words"].pop()

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_word_count(self):

        self.report["frame_word_count"] = 99

        with self.assertRaises(ValueError):
            self.validate()

    def test_modified_review_flag(self):

        self.report["review_required"] = not (
            self.report["review_required"]
        )

        with self.assertRaises(ValueError):
            self.validate()

    def test_false_production_approval(self):

        self.report["production_ready"] = True

        with self.assertRaises(ValueError):
            self.validate()

    def test_wrong_fps(self):

        with self.assertRaises(ValueError):
            self.validate(fps=24)

    def test_wrong_total_frames(self):

        with self.assertRaises(ValueError):
            self.validate(total_frames=500)

    def test_valid_24fps(self):

        self.report = self.build_report(
            fps=24,
            total_frames=392
        )

        self.assertTrue(
            self.validate(
                fps=24,
                total_frames=392
            )["valid"]
        )

    def test_valid_60fps(self):

        self.report = self.build_report(
            fps=60,
            total_frames=978
        )

        self.assertTrue(
            self.validate(
                fps=60,
                total_frames=978
            )["valid"]
        )

    def test_valid_fallback(self):

        self.dialogue["word_level_timing_eligible"] = False

        self.report = self.build_report()

        result = self.validate()

        self.assertTrue(result["valid"])
        self.assertEqual(result["validated_words"], 0)

    def test_fabricated_fallback_words(self):

        self.dialogue["word_level_timing_eligible"] = False

        self.report = self.build_report()

        self.report["frame_words"] = [
            {"index": 0, "start_frame": 90}
        ]

        with self.assertRaises(ValueError):
            self.validate()

    def test_missing_report_field(self):

        del self.report["frame_timing_valid"]

        with self.assertRaises(ValueError):
            self.validate()

    def test_unexpected_report_field(self):

        self.report["unknown_field"] = True

        with self.assertRaises(ValueError):
            self.validate()

    def test_input_preservation(self):

        original_report = deepcopy(self.report)
        original_dialogue = deepcopy(self.dialogue)

        self.validate()

        self.assertEqual(self.report, original_report)
        self.assertEqual(self.dialogue, original_dialogue)

    def test_production_safety(self):

        self.assertFalse(
            self.validate()["production_ready"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
