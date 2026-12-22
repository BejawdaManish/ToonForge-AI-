import json
import wave
import shutil
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from subtitle_audio_consistency_validator import (
    validate_audio_timeline_consistency
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


EPISODE = Path("outputs/episodes/009_repaired")


class AudioConsistencyTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.original_snapshot = snapshot_episode(
            EPISODE
        )

    def setUp(self):

        self.temp = TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.episode = Path(
            self.temp.name
        ) / EPISODE.name

        self.episode.mkdir()

        shutil.copy2(
            EPISODE / "story.json",
            self.episode / "story.json"
        )

        shutil.copytree(
            EPISODE / "audio",
            self.episode / "audio"
        )

        self.audio = self.episode / "audio"

    @classmethod
    def tearDownClass(cls):

        if snapshot_episode(EPISODE) != cls.original_snapshot:

            raise AssertionError(
                "Original production files modified"
            )

    def validate(self):

        return validate_audio_timeline_consistency(
            self.episode
        )

    def modify_json(self, relative, callback):

        path = self.episode / relative

        data = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        callback(data)

        path.write_text(
            json.dumps(data, ensure_ascii=False),
            encoding="utf-8"
        )

    def modify_timeline(self, index, key, value):

        self.modify_json(
            "audio/timeline.json",
            lambda data: data[index].update({
                key: value
            })
        )

    def modify_manifest(self, key, value):

        self.modify_json(
            "audio/audio_manifest.json",
            lambda data: data.update({
                key: value
            })
        )

    def rewrite_wav(
        self,
        name,
        rate=None,
        channels=None,
        width=None,
        remove_samples=0
    ):

        path = self.audio / name

        with wave.open(str(path), "rb") as source:

            original_rate = source.getframerate()
            original_channels = source.getnchannels()
            original_width = source.getsampwidth()

            samples = source.getnframes()

            data = source.readframes(
                samples - remove_samples
            )

        with wave.open(str(path), "wb") as target:

            target.setframerate(
                original_rate if rate is None else rate
            )

            target.setnchannels(
                original_channels
                if channels is None else channels
            )

            target.setsampwidth(
                original_width if width is None else width
            )

            target.writeframes(data)

    def test_valid_episode(self):

        result = self.validate()

        self.assertEqual(result["status"], "PASSED")
        self.assertEqual(result["total_dialogues"], 6)
        self.assertEqual(result["expected_samples"], 391200)
        self.assertEqual(result["maximum_duration_error"], 0)

    def test_deterministic_validation(self):

        self.assertEqual(
            self.validate(),
            self.validate()
        )

    def test_invalid_sample_rate(self):

        self.rewrite_wav(
            "line_0.wav",
            rate=22050
        )

        with self.assertRaisesRegex(
            ValueError, "Sample rate mismatch"
        ):
            self.validate()

    def test_invalid_channels(self):

        self.rewrite_wav(
            "line_0.wav",
            channels=2
        )

        with self.assertRaisesRegex(
            ValueError, "Channel mismatch"
        ):
            self.validate()

    def test_invalid_sample_width(self):

        self.rewrite_wav(
            "line_0.wav",
            width=1
        )

        with self.assertRaisesRegex(
            ValueError, "Sample width mismatch"
        ):
            self.validate()

    def test_shortened_dialogue_audio(self):

        self.rewrite_wav(
            "line_0.wav",
            remove_samples=100
        )

        with self.assertRaisesRegex(
            ValueError, "WAV duration mismatch"
        ):
            self.validate()

    def test_shortened_conversation(self):

        self.rewrite_wav(
            "conversation.wav",
            remove_samples=100
        )

        with self.assertRaisesRegex(
            ValueError, "Conversation sample count mismatch"
        ):
            self.validate()

    def test_shortened_mixed_audio(self):

        self.rewrite_wav(
            "conversation_mixed.wav",
            remove_samples=100
        )

        with self.assertRaisesRegex(
            ValueError, "Mixed audio sample count mismatch"
        ):
            self.validate()

    def test_missing_dialogue_audio(self):

        (self.audio / "line_0.wav").unlink()

        with self.assertRaises(FileNotFoundError):
            self.validate()

    def test_missing_conversation(self):

        (self.audio / "conversation.wav").unlink()

        with self.assertRaises(FileNotFoundError):
            self.validate()

    def test_corrupted_wav(self):

        (self.audio / "line_0.wav").write_bytes(
            b"Invalid WAV content"
        )

        with self.assertRaises((wave.Error, EOFError)):
            self.validate()

    def test_truncated_wav(self):

        path = self.audio / "line_0.wav"

        data = path.read_bytes()

        path.write_bytes(data[:-200])

        with self.assertRaisesRegex(
            ValueError, "Truncated WAV data"
        ):
            self.validate()

    def test_overlapping_dialogues(self):

        self.modify_timeline(
            1, "start", 2.0
        )

        with self.assertRaisesRegex(
            ValueError, "Overlapping dialogues"
        ):
            self.validate()

    def test_incorrect_pause(self):

        self.modify_timeline(
            0, "pause_after", 0.8
        )

        with self.assertRaisesRegex(
            ValueError, "Dialogue pause mismatch"
        ):
            self.validate()

    def test_negative_pause(self):

        self.modify_timeline(
            0, "pause_after", -0.1
        )

        with self.assertRaisesRegex(
            ValueError, "Invalid duration or pause"
        ):
            self.validate()

    def test_invalid_duration(self):

        self.modify_timeline(
            0, "duration", 10.0
        )

        with self.assertRaisesRegex(
            ValueError, "Timeline duration mismatch"
        ):
            self.validate()

    def test_nonfinite_timeline(self):

        self.modify_timeline(
            0, "start", float("nan")
        )

        with self.assertRaisesRegex(
            ValueError, "Non-finite timeline value"
        ):
            self.validate()

    def test_invalid_dialogue_sequence(self):

        self.modify_timeline(
            0, "index", 5
        )

        with self.assertRaisesRegex(
            ValueError, "Dialogue sequence mismatch"
        ):
            self.validate()

    def test_invalid_audio_filename(self):

        self.modify_timeline(
            0, "audio", "line_1.wav"
        )

        with self.assertRaisesRegex(
            ValueError, "Audio filename mismatch"
        ):
            self.validate()

    def test_speaker_mismatch(self):

        self.modify_timeline(
            0, "speaker", "Unknown"
        )

        with self.assertRaisesRegex(
            ValueError, "Dialogue speaker mismatch"
        ):
            self.validate()

    def test_spoken_text_mismatch(self):

        self.modify_timeline(
            0, "text", "Modified dialogue"
        )

        with self.assertRaisesRegex(
            ValueError, "Dialogue text mismatch"
        ):
            self.validate()

    def test_emotion_mismatch(self):

        self.modify_timeline(
            0, "emotion", "Modified emotion"
        )

        with self.assertRaisesRegex(
            ValueError, "Dialogue emotion mismatch"
        ):
            self.validate()

    def test_manifest_frame_mismatch(self):

        self.modify_manifest(
            "total_frames", 490
        )

        with self.assertRaisesRegex(
            ValueError, "Manifest frame duration mismatch"
        ):
            self.validate()

    def test_manifest_dialogue_count(self):

        self.modify_manifest(
            "total_lines", 7
        )

        with self.assertRaisesRegex(
            ValueError, "Dialogue count mismatch"
        ):
            self.validate()

    def test_invalid_fps(self):

        self.modify_manifest(
            "fps", 25
        )

        with self.assertRaisesRegex(
            ValueError, "Unsupported FPS"
        ):
            self.validate()

    def test_final_pause_overflow(self):

        self.modify_timeline(
            5, "pause_after", 5.0
        )

        with self.assertRaisesRegex(
            ValueError, "Final pause exceeds episode duration"
        ):
            self.validate()

    def test_protected_files(self):

        before = snapshot_episode(
            self.episode
        )

        self.validate()

        self.assertEqual(
            snapshot_episode(self.episode),
            before
        )

    def test_production_safety(self):

        result = self.validate()

        self.assertFalse(
            result["production_ready"]
        )

        self.assertFalse(
            result["production_files_modified"]
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
