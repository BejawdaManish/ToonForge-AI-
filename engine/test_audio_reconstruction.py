import json
import wave
import hashlib
import tempfile
import unittest

from pathlib import Path

from audio_reconstruction_engine import reconstruct_audio


class AudioReconstructionTests(unittest.TestCase):

    def setUp(self):

        self.workspace = tempfile.TemporaryDirectory()

        self.root = Path(self.workspace.name)

        self.source = self.root / "original"
        self.replacement = self.root / "replacement"
        self.destination = self.root / "reconstructed"

        self.source.mkdir()
        self.replacement.mkdir()

        self.rate = 24000
        self.fps = 30

        timeline = []

        for index in range(6):

            self.create_line(
                self.source,
                index,
                duration=1.0,
                amplitude=1000 + index * 100
            )

            start = index * 1.3

            timeline.append({
                "index": index,
                "speaker": "A" if index % 2 == 0 else "B",
                "text": f"Dialogue {index}",
                "emotion": "neutral",
                "start": start,
                "end": start + 1.0,
                "duration": 1.0,
                "pause_after": 0.3,
                "audio": f"line_{index}.wav",
                "cue_file": f"line_{index}.json"
            })

        self.write_json(
            self.source / "timeline.json",
            timeline
        )

        self.write_json(
            self.source / "audio_manifest.json",
            {
                "project": "ToonForge AI",
                "version": "1.0",
                "sample_rate": self.rate,
                "fps": self.fps,
                "duration": 7.8,
                "total_frames": 234,
                "total_lines": 6,
                "total_cues": 12,
                "speakers": ["A", "B"],
                "audio_mixing": True,
                "mixed_audio": "conversation_mixed.wav",
                "mixed_audio_sha256": "old_hash",
                "sound_effects": 2
            }
        )

        self.create_line(
            self.replacement,
            1,
            duration=1.5,
            amplitude=2000
        )

    def tearDown(self):

        self.workspace.cleanup()

    def write_json(self, path, data):

        path.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

    def read_json(self, path):

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    def digest(self, path):

        return hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

    def snapshot(self, folder):

        return {
            str(path.relative_to(folder)): self.digest(path)
            for path in folder.rglob("*")
            if path.is_file()
        }

    def create_line(
        self,
        folder,
        index,
        duration,
        amplitude,
        rate=24000
    ):

        samples = round(duration * rate)

        pcm = int(amplitude).to_bytes(
            2, "little", signed=True
        ) * samples

        with wave.open(
            str(folder / f"line_{index}.wav"),
            "wb"
        ) as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(pcm)

        self.write_json(
            folder / f"line_{index}.json",
            {
                "mouthCues": [
                    {
                        "start": 0.0,
                        "end": duration / 2,
                        "value": "A"
                    },
                    {
                        "start": duration / 2,
                        "end": duration,
                        "value": "B"
                    }
                ]
            }
        )

    def reconstruct(self, index=1):

        return reconstruct_audio(
            self.source,
            self.destination,
            self.replacement,
            index
        )

    def test_successful_reconstruction(self):

        report = self.reconstruct()

        self.assertEqual(report["status"], "PASSED")
        self.assertEqual(report["total_dialogues"], 6)
        self.assertEqual(report["preserved_dialogues"], 5)
        self.assertEqual(report["replaced_dialogues"], 1)

    def test_original_files_preserved(self):

        before = self.snapshot(self.source)

        self.reconstruct()

        self.assertEqual(
            before,
            self.snapshot(self.source)
        )

    def test_replacement_files_preserved(self):

        before = self.snapshot(self.replacement)

        self.reconstruct()

        self.assertEqual(
            before,
            self.snapshot(self.replacement)
        )

    def test_unchanged_dialogues(self):

        self.reconstruct()

        for index in (0, 2, 3, 4, 5):

            for extension in ("wav", "json"):

                name = f"line_{index}.{extension}"

                self.assertEqual(
                    self.digest(self.source / name),
                    self.digest(self.destination / name)
                )

    def test_replacement_identity(self):

        self.reconstruct()

        for extension in ("wav", "json"):

            name = f"line_1.{extension}"

            self.assertEqual(
                self.digest(self.replacement / name),
                self.digest(self.destination / name)
            )

    def test_longer_audio_duration(self):

        report = self.reconstruct()

        self.assertAlmostEqual(
            report["new_duration"], 8.3
        )

        self.assertEqual(report["new_frames"], 249)
        self.assertEqual(report["frame_difference"], 15)

    def test_shorter_audio_duration(self):

        self.create_line(
            self.replacement,
            1,
            duration=0.5,
            amplitude=2000
        )

        report = self.reconstruct()

        self.assertAlmostEqual(
            report["new_duration"], 7.3
        )

        self.assertEqual(report["new_frames"], 219)
        self.assertEqual(report["frame_difference"], -15)

    def test_timeline_shift(self):

        self.reconstruct()

        timeline = self.read_json(
            self.destination / "timeline.json"
        )

        self.assertAlmostEqual(timeline[0]["start"], 0.0)
        self.assertAlmostEqual(timeline[1]["start"], 1.3)
        self.assertAlmostEqual(timeline[1]["end"], 2.8)
        self.assertAlmostEqual(timeline[2]["start"], 3.1)

    def test_global_cue_timing(self):

        self.reconstruct()

        timeline = self.read_json(
            self.destination / "timeline.json"
        )

        cues = self.read_json(
            self.destination / "mouth_cues.json"
        )["mouthCues"]

        self.assertEqual(len(cues), 12)

        for cue in cues:

            line = timeline[cue["line_index"]]

            self.assertEqual(
                cue["speaker"], line["speaker"]
            )

            self.assertGreaterEqual(
                cue["start"], line["start"] - 0.000001
            )

            self.assertLessEqual(
                cue["end"], line["end"] + 0.000001
            )

            self.assertGreater(
                cue["end"], cue["start"]
            )

    def test_frame_aligned_audio(self):

        report = self.reconstruct()

        with wave.open(
            str(self.destination / "conversation.wav"),
            "rb"
        ) as wav:

            self.assertEqual(wav.getframerate(), 24000)
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getsampwidth(), 2)

            self.assertEqual(
                wav.getnframes(),
                report["new_frames"] * 800
            )

    def test_stale_mix_metadata_removed(self):

        self.reconstruct()

        manifest = self.read_json(
            self.destination / "audio_manifest.json"
        )

        self.assertFalse(manifest["audio_mixing"])
        self.assertIsNone(manifest["mixed_audio"])
        self.assertIsNone(manifest["mix_report"])
        self.assertEqual(manifest["sound_effects"], 0)

        self.assertNotIn(
            "mixed_audio_sha256", manifest
        )

    def test_existing_destination_protected(self):

        self.destination.mkdir()

        sentinel = self.destination / "protected.txt"

        sentinel.write_text("preserve me")

        with self.assertRaises(FileExistsError):
            self.reconstruct()

        self.assertEqual(
            sentinel.read_text(), "preserve me"
        )

    def test_invalid_replacement_index(self):

        for index in (-1, 6, 100):

            with self.subTest(index=index):

                with self.assertRaises(ValueError):
                    self.reconstruct(index=index)

        self.assertFalse(self.destination.exists())

    def test_invalid_sample_rate(self):

        self.create_line(
            self.replacement,
            1,
            duration=1.5,
            amplitude=2000,
            rate=16000
        )

        before = self.snapshot(self.source)

        with self.assertRaises(AssertionError):
            self.reconstruct()

        self.assertEqual(
            before,
            self.snapshot(self.source)
        )

    def test_invalid_mouth_shape(self):

        self.write_json(
            self.replacement / "line_1.json",
            {
                "mouthCues": [
                    {
                        "start": 0.0,
                        "end": 1.0,
                        "value": "INVALID"
                    }
                ]
            }
        )

        with self.assertRaises(AssertionError):
            self.reconstruct()


if __name__ == "__main__":
    unittest.main(verbosity=2)
