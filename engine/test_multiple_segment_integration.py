import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy

from unified_subtitle_synchronization_engine import (
    synchronize_episode
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_subtitle_integrity_validator import (
    validate_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode
)

from speech_metrics_engine import (
    calculate_speech_metrics
)

from speech_alignment_engine import (
    align_speech
)

from subtitle_report_validator import (
    validate_subtitle_report
)


class MockLongDialogueVerifier:

    def verify_dialogue(
        self,
        audio_path,
        expected,
        language="en"
    ):

        metrics = calculate_speech_metrics(
            expected,
            expected
        )

        timestamps = []

        for index, word in enumerate(expected.split()):

            start = round(index * 0.6 + 0.1, 6)

            timestamps.append({
                "word": word,
                "start": start,
                "end": round(start + 0.5, 6),
                "probability": 0.99
            })

        return {
            "audio": audio_path.name,
            "language": language,
            "expected": expected,
            "transcribed": expected,
            "duration": 12.0,
            "status": "EXACT_MATCH",
            "review_reasons": [],
            "metrics": metrics,
            "alignment": align_speech(
                expected,
                expected
            ),
            "word_timestamps": timestamps
        }


class MultipleSegmentTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.workspace = TemporaryDirectory()

        cls.addClassCleanup(cls.workspace.cleanup)

        cls.episode = (
            Path(cls.workspace.name)
            / "multi_segment_fixture"
        )

        audio = cls.episode / "audio"

        audio.mkdir(parents=True)

        cls.text = (
            "Today we are going to learn how artificial "
            "intelligence helps students understand difficult "
            "concepts through simple explanations and examples."
        )

        cls.story = {
            "title": "Multiple Segment Test",
            "environment": "classroom",
            "dialogue": [{
                "speaker": "A",
                "text": cls.text,
                "emotion": "neutral"
            }]
        }

        timeline = [{
            "index": 0,
            "speaker": "A",
            "text": cls.text,
            "emotion": "neutral",
            "start": 0.0,
            "end": 12.0,
            "duration": 12.0,
            "audio": "line_0.wav",
            "pause_after": 0.3
        }]

        manifest = {
            "total_lines": 1,
            "duration": 12.3,
            "fps": 30,
            "total_frames": 369
        }

        (audio / "line_0.wav").write_bytes(
            b"synthetic-multiple-segment-test-audio"
        )

        for path, data in (
            (cls.episode / "story.json", cls.story),
            (audio / "timeline.json", timeline),
            (audio / "audio_manifest.json", manifest)
        ):

            path.write_text(
                json.dumps(data, ensure_ascii=False),
                encoding="utf-8"
            )

        cls.protected = snapshot_episode(cls.episode)

        cls.sync = synchronize_episode(
            cls.episode,
            language="en",
            verifier=MockLongDialogueVerifier()
        )

        cls.original_sync = deepcopy(cls.sync)

        cls.report = build_unified_subtitle_report(
            cls.episode,
            cls.sync,
            language="en",
            mode="english",
            style="karaoke"
        )

        cls.entry = cls.report["entries"][0]

    def test_report_status(self):

        self.assertEqual(
            self.report["status"], "PASSED"
        )

    def test_single_dialogue(self):

        self.assertEqual(
            self.report["summary"]["subtitles"], 1
        )

        self.assertEqual(
            len(self.report["entries"]), 1
        )

    def test_multiple_segments(self):

        self.assertGreater(
            self.entry["segment_count"], 1
        )

    def test_segment_summary(self):

        self.assertEqual(
            self.report["summary"]["total_segments"],
            len(self.entry["segments"])
        )

    def test_exact_text(self):

        reconstructed = " ".join(
            " ".join(
                segment["formatted_text"].split()
            )
            for segment in self.entry["segments"]
        )

        self.assertEqual(
            reconstructed, self.text
        )

    def test_two_line_limit(self):

        for segment in self.entry["segments"]:

            self.assertLessEqual(
                len(segment["formatted_text"].splitlines()),
                2
            )

    def test_segment_sequence(self):

        self.assertEqual(
            [
                segment["index"]
                for segment in self.entry["segments"]
            ],
            list(range(self.entry["segment_count"]))
        )

    def test_nonoverlapping_frames(self):

        previous = 0

        for segment in self.entry["segments"]:

            self.assertGreaterEqual(
                segment["start_frame"], previous
            )

            self.assertGreater(
                segment["end_frame_exclusive"],
                segment["start_frame"]
            )

            previous = segment["end_frame_exclusive"]

    def test_verified_timing(self):

        self.assertTrue(
            self.entry["word_level_enabled"]
        )

    def test_highlight_coverage(self):

        words = []

        for segment in self.entry["segments"]:

            words.extend(
                highlight["word"]
                for highlight in
                segment["highlighting"]["highlights"]
            )

        self.assertEqual(words, self.text.split())

    def test_audio_integrity(self):

        result = validate_unified_subtitle_report(
            self.episode,
            self.sync,
            self.report,
            language="en",
            mode="english",
            style="karaoke"
        )

        self.assertTrue(result["valid"])

    def test_missing_segment_rejected(self):

        candidate = deepcopy(self.report)

        candidate["entries"][0]["segments"].pop()

        with self.assertRaises(ValueError):

            validate_unified_subtitle_report(
                self.episode,
                self.sync,
                candidate,
                language="en",
                mode="english",
                style="karaoke"
            )

    def test_legacy_limitation(self):

        with self.assertRaises(ValueError):

            validate_subtitle_report(
                self.story,
                self.report,
                "en"
            )

    def test_file_preservation(self):

        self.assertEqual(
            snapshot_episode(self.episode),
            self.protected
        )

    def test_sync_preservation(self):

        self.assertEqual(
            self.sync, self.original_sync
        )

    def test_production_safety(self):

        self.assertFalse(
            self.report["production_ready"]
        )

        self.assertFalse(
            self.report["render_verified"]
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        MultipleSegmentTests
    )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    if not result.wasSuccessful():
        raise SystemExit(1)

    report = MultipleSegmentTests.report

    print("=" * 65)
    print("MULTIPLE SEGMENT INTEGRATION SUMMARY")
    print("=" * 65)

    for key, value in report["summary"].items():

        print(key.upper() + ":", value)

    print("SYNTHETIC_FIXTURE: True")
    print("PRODUCTION_READY: False")
    print("MULTIPLE SEGMENT INTEGRATION SUCCESS")
