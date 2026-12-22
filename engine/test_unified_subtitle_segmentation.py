import unittest
import json

from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy

from unified_subtitle_synchronization_engine import (
    synchronize_episode
)

from unified_subtitle_segmentation_engine import (
    build_episode_segmentation,
    snapshot_episode
)


class MockVerifier:

    def verify_dialogue(
        self,
        audio_path,
        expected,
        language="hi"
    ):

        from speech_metrics_engine import (
            calculate_speech_metrics
        )

        from speech_alignment_engine import (
            align_speech
        )

        detected = (
            expected
            if Path(audio_path).stem == "line_0"
            else "wrong"
        )

        metrics = calculate_speech_metrics(
            expected,
            detected
        )

        return {
            "audio": audio_path.name,
            "language": language,
            "expected": expected,
            "transcribed": detected,
            "duration": 1.0,
            "status": (
                "EXACT_MATCH"
                if metrics["exact_match"]
                else "REVIEW_REQUIRED"
            ),
            "review_reasons": (
                []
                if metrics["exact_match"]
                else ["Speech mismatch"]
            ),
            "metrics": metrics,
            "alignment": align_speech(
                expected,
                detected
            ),
            "word_timestamps": [{
                "word": detected,
                "start": 0.1,
                "end": 0.8,
                "probability": 0.95
            }]
        }


class UnifiedSegmentationTests(unittest.TestCase):

    def setUp(self):

        self.workspace = TemporaryDirectory()

        self.addCleanup(self.workspace.cleanup)

        self.episode = (
            Path(self.workspace.name) / "test_episode"
        )

        self.audio = self.episode / "audio"

        self.audio.mkdir(parents=True)

        self.timeline = []

        for index, text in enumerate(["Hello", "World"]):

            start = index * 1.3

            audio_path = (
                self.audio / f"line_{index}.wav"
            )

            audio_path.write_bytes(
                f"test-audio-{index}".encode()
            )

            self.timeline.append({
                "index": index,
                "speaker": "A" if index == 0 else "B",
                "text": text,
                "emotion": "neutral",
                "start": start,
                "end": start + 1.0,
                "duration": 1.0,
                "audio": audio_path.name,
                "pause_after": 0.3
            })

        self.timeline_path = (
            self.audio / "timeline.json"
        )

        self.timeline_path.write_text(
            json.dumps(self.timeline),
            encoding="utf-8"
        )

        self.manifest_path = (
            self.audio / "audio_manifest.json"
        )

        self.manifest_path.write_text(
            json.dumps({
                "total_lines": 2,
                "duration": 2.6,
                "fps": 30,
                "total_frames": 78
            }),
            encoding="utf-8"
        )

        self.sync = synchronize_episode(
            self.episode,
            language="en",
            verifier=MockVerifier()
        )

    def build(self, **kwargs):

        return build_episode_segmentation(
            self.episode,
            self.sync,
            **kwargs
        )

    def test_complete_integration(self):

        self.assertEqual(
            self.build()["status"],
            "PASSED"
        )

    def test_dialogue_count(self):

        self.assertEqual(
            self.build()["total_dialogues"], 2
        )

    def test_segment_count(self):

        self.assertEqual(
            self.build()["total_segments"], 2
        )

    def test_verified_segments(self):

        self.assertEqual(
            self.build()["verified_segments"], 1
        )

    def test_fallback_segments(self):

        self.assertEqual(
            self.build()["fallback_segments"], 1
        )

    def test_visible_segments(self):

        self.assertEqual(
            self.build()["visible_segments"], 2
        )

    def test_validated_words(self):

        self.assertEqual(
            self.build()["validated_words"], 2
        )

    def test_verified_frames(self):

        segment = self.build()["entries"][0]["segments"][0]

        self.assertEqual(segment["start_frame"], 3)
        self.assertEqual(segment["end_frame_exclusive"], 24)

    def test_fallback_frames(self):

        segment = self.build()["entries"][1]["segments"][0]

        self.assertEqual(segment["start_frame"], 39)
        self.assertEqual(segment["end_frame_exclusive"], 69)

    def test_text_preservation(self):

        report = self.build()

        self.assertEqual(
            report["entries"][0]["normalized_text"],
            "Hello"
        )

        self.assertEqual(
            report["entries"][1]["normalized_text"],
            "World"
        )

    def test_invalid_layout_preservation(self):

        report = self.build(max_chars_per_line=3)

        self.assertEqual(report["invalid_layouts"], 2)

        self.assertTrue(
            all(
                entry["review_required"]
                for entry in report["entries"]
            )
        )

    def test_no_overlap(self):

        entries = self.build()["entries"]

        self.assertLessEqual(
            entries[0]["segments"][-1]["end_frame_exclusive"],
            entries[1]["segments"][0]["start_frame"]
        )

    def test_stale_audio_rejected(self):

        (self.audio / "line_0.wav").write_bytes(
            b"modified audio"
        )

        with self.assertRaises(ValueError):
            self.build()

    def test_modified_timeline_rejected(self):

        self.timeline_path.write_text(
            "[]",
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            self.build()

    def test_modified_manifest_rejected(self):

        self.manifest_path.write_text(
            "{}",
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            self.build()

    def test_wrong_episode_rejected(self):

        self.sync["episode"] = "wrong_episode"

        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_status_rejected(self):

        self.sync["status"] = "FAILED"

        with self.assertRaises(ValueError):
            self.build()

    def test_protected_files(self):

        self.assertEqual(
            self.build()["protected_files"], 4
        )

    def test_file_preservation(self):

        original = snapshot_episode(self.episode)

        self.build()

        self.assertEqual(
            snapshot_episode(self.episode),
            original
        )

    def test_report_preservation(self):

        original = deepcopy(self.sync)

        self.build()

        self.assertEqual(self.sync, original)

    def test_integrity_flags(self):

        report = self.build()

        for key in [
            "production_integrity",
            "audio_integrity",
            "text_integrity",
            "timing_integrity",
            "frame_integrity"
        ]:

            self.assertTrue(report[key])

    def test_production_safety(self):

        report = self.build()

        self.assertFalse(report["production_ready"])

        for entry in report["entries"]:

            self.assertFalse(entry["production_ready"])

    def test_deterministic_output(self):

        self.assertEqual(
            self.build(),
            self.build()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
