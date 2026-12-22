import json
import unittest
import tempfile

from pathlib import Path
from copy import deepcopy

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from unified_subtitle_synchronization_engine import (
    synchronize_episode
)

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)

from speech_metrics_engine import (
    calculate_speech_metrics
)


class MockVerifier:

    def verify_dialogue(
        self,
        audio_path,
        expected,
        language="hi"
    ):

        detected = (
            expected
            if Path(audio_path).stem == "line_0"
            else "गलत"
        )

        metrics = calculate_speech_metrics(
            expected,
            detected
        )

        exact = metrics["exact_match"]

        return {
            "audio": str(audio_path),
            "language": language,
            "expected": expected,
            "transcribed": detected,
            "duration": 1.0,
            "status": (
                "EXACT_MATCH"
                if exact else "REVIEW_REQUIRED"
            ),
            "review_reasons": (
                [] if exact else ["Speech mismatch"]
            ),
            "metrics": metrics,
            "word_timestamps": [
                {
                    "word": detected,
                    "start": 0.1,
                    "end": 0.8,
                    "probability": 0.95
                }
            ]
        }


class UnifiedWordTimingTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.episode = Path(self.temp.name) / "test_episode"
        self.audio = self.episode / "audio"

        self.audio.mkdir(parents=True)

        self.timeline = [
            {
                "index": 0,
                "speaker": "A",
                "text": "सर",
                "emotion": "neutral",
                "start": 0.0,
                "end": 1.0,
                "duration": 1.0,
                "audio": "line_0.wav"
            },
            {
                "index": 1,
                "speaker": "B",
                "text": "आज",
                "emotion": "neutral",
                "start": 1.3,
                "end": 2.3,
                "duration": 1.0,
                "audio": "line_1.wav"
            }
        ]

        self.manifest = {
            "total_lines": 2,
            "duration": 2.6,
            "fps": 30,
            "total_frames": 78
        }

        self.write_json(
            self.audio / "timeline.json",
            self.timeline
        )

        self.write_json(
            self.audio / "audio_manifest.json",
            self.manifest
        )

        for index in range(2):

            path = self.audio / f"line_{index}.wav"

            path.write_bytes(
                f"mock-audio-{index}".encode()
            )

        self.source = synchronize_episode(
            self.episode,
            language="hi",
            verifier=MockVerifier()
        )

    def write_json(self, path, data):

        path.write_text(
            json.dumps(data, ensure_ascii=False),
            encoding="utf-8"
        )

    def build(self):

        return build_episode_word_timing(
            self.episode,
            self.source
        )

    def test_complete_integration(self):

        result = self.build()

        self.assertEqual(result["status"], "PASSED")
        self.assertEqual(result["total_dialogues"], 2)

    def test_word_level_count(self):

        self.assertEqual(
            self.build()["word_level_dialogues"],
            1
        )

    def test_fallback_count(self):

        self.assertEqual(
            self.build()["fallback_dialogues"],
            1
        )

    def test_timed_word_count(self):

        self.assertEqual(
            self.build()["total_timed_words"],
            1
        )

    def test_verified_frames(self):

        word = self.build()["entries"][0]["frame_words"][0]

        self.assertEqual(word["start_frame"], 3)
        self.assertEqual(word["end_frame_exclusive"], 24)

    def test_no_fabricated_fallback(self):

        entry = self.build()["entries"][1]

        self.assertEqual(entry["frame_words"], [])
        self.assertFalse(entry["word_level_enabled"])

    def test_episode_identity(self):

        self.source["episode"] = "wrong"

        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_status(self):

        self.source["status"] = "FAILED"

        with self.assertRaises(ValueError):
            self.build()

    def test_stale_audio(self):

        (self.audio / "line_0.wav").write_bytes(
            b"modified"
        )

        with self.assertRaises(ValueError):
            self.build()

    def test_modified_timeline(self):

        self.timeline[0]["text"] = "गलत"

        self.write_json(
            self.audio / "timeline.json",
            self.timeline
        )

        with self.assertRaises(ValueError):
            self.build()

    def test_modified_manifest(self):

        self.manifest["fps"] = 60

        self.write_json(
            self.audio / "audio_manifest.json",
            self.manifest
        )

        with self.assertRaises(ValueError):
            self.build()

    def test_modified_duration(self):

        self.source["episode_duration"] = 10.0

        with self.assertRaises(ValueError):
            self.build()

    def test_missing_dialogue(self):

        self.source["dialogues"].pop()

        with self.assertRaises(ValueError):
            self.build()

    def test_corrupted_word_timing(self):

        self.source["dialogues"][0]["word_timestamps"][0]["end"] = 20.0

        with self.assertRaises(ValueError):
            self.build()

    def test_protected_files(self):

        before = {
            path: audio_sha256(path)
            for path in self.episode.rglob("*")
            if path.is_file()
        }

        result = self.build()

        after = {
            path: audio_sha256(path)
            for path in self.episode.rglob("*")
            if path.is_file()
        }

        self.assertEqual(before, after)
        self.assertTrue(result["production_integrity"])
        self.assertEqual(result["protected_files"], 4)

    def test_input_preservation(self):

        original = deepcopy(self.source)

        self.build()

        self.assertEqual(self.source, original)

    def test_production_safety(self):

        result = self.build()

        self.assertFalse(result["production_ready"])

        for entry in result["entries"]:

            self.assertFalse(entry["production_ready"])

    def test_deterministic_output(self):

        self.assertEqual(
            self.build(),
            self.build()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
