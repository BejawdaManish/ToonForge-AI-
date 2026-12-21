import sys
import json
import wave
import tempfile
import unittest
import subprocess

from pathlib import Path

from dialogue_regeneration_manager import (
    DialogueRegenerationManager,
    approve_candidate,
    snapshot,
    sha256
)


class MockVerifier:

    def __init__(self, statuses):

        self.statuses = list(statuses)
        self.calls = 0

    def verify_dialogue(
        self, audio, expected, language="hi"
    ):

        status = self.statuses[self.calls]

        self.calls += 1

        exact = status == "EXACT_MATCH"

        return {
            "status": status,
            "expected": expected,
            "transcribed": (
                expected if exact else "Incorrect dialogue"
            ),
            "metrics": {
                "wer_percent": 0.0 if exact else 25.0,
                "cer_percent": 0.0 if exact else 10.0
            }
        }


class RegenerationManagerTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.root = Path(self.temp.name)

        self.episode = self.root / "episode"
        self.workspace = self.root / "regeneration"

        self.episode.mkdir()

        (self.episode / "audio").mkdir()

        self.story = {
            "title": "Regression test",
            "dialogue": [
                {
                    "speaker": "A",
                    "text": "First dialogue",
                    "emotion": "neutral"
                },
                {
                    "speaker": "B",
                    "text": "Second dialogue",
                    "emotion": "neutral"
                }
            ]
        }

        self.write_json(
            self.episode / "story.json",
            self.story
        )

        self.write_json(
            self.episode / "audio/audio_manifest.json",
            {
                "voice_backend": "indic-parler",
                "selected_voices": {
                    "A": "Aman",
                    "B": "Rohit"
                }
            }
        )

        for index in range(2):

            self.create_audio(
                self.episode / "audio"
                / f"line_{index}.wav"
            )

        (self.episode / "final.mp4").write_bytes(
            b"protected original video"
        )

        self.calls = []

    def tearDown(self):

        self.temp.cleanup()

    def write_json(self, path, data):

        path.write_text(
            json.dumps(data),
            encoding="utf-8"
        )

    def create_audio(self, path):

        with wave.open(str(path), "wb") as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(44100)

            wav.writeframes(
                b"\x00\x04" * 44100
            )

    def mock_runner(self, command, **kwargs):

        self.calls.append(command)

        output = Path(
            command[command.index("--output") + 1]
        )

        index = int(
            command[command.index("--line-index") + 1]
        )

        offset = int(
            command[command.index("--seed-offset") + 1]
        )

        output.mkdir()

        line = self.story["dialogue"][index]

        audio = output / f"line_{index}_raw.wav"

        self.create_audio(audio)

        self.write_json(
            output / "voice_report.json",
            {
                "lines": [
                    {
                        "index": index,
                        "speaker": line["speaker"],
                        "voice": (
                            "Aman"
                            if line["speaker"] == "A"
                            else "Rohit"
                        ),
                        "text": line["text"],
                        "emotion": line["emotion"],
                        "seed": (
                            1000 + index * 100 + 1 + offset
                        )
                    }
                ]
            }
        )

        return subprocess.CompletedProcess(
            command, 0
        )

    def failed_runner(self, command, **kwargs):

        self.calls.append(command)

        raise subprocess.CalledProcessError(
            1, command
        )

    def manager(self, statuses, runner=None):

        return DialogueRegenerationManager(
            parler_python=sys.executable,
            verifier=MockVerifier(statuses),
            runner=runner or self.mock_runner
        )

    def generate(self, statuses, **kwargs):

        return self.manager(statuses).generate_candidates(
            self.episode,
            self.workspace,
            line_index=1,
            **kwargs
        )

    def test_exact_match_stops_early(self):

        report = self.generate(["EXACT_MATCH"])

        self.assertEqual(len(self.calls), 1)

        self.assertEqual(
            report["status"],
            "AWAITING_MANUAL_APPROVAL"
        )

        self.assertFalse(report["approved"])

    def test_retry_until_exact_match(self):

        report = self.generate([
            "REVIEW_REQUIRED",
            "REVIEW_REQUIRED",
            "EXACT_MATCH"
        ])

        self.assertEqual(len(self.calls), 3)

        self.assertEqual(
            report["candidates"][-1]["status"],
            "EXACT_MATCH"
        )

    def test_bounded_retry_limit(self):

        report = self.generate(
            ["REVIEW_REQUIRED"] * 3,
            max_candidates=3
        )

        self.assertEqual(len(self.calls), 3)

        self.assertEqual(
            report["usable_candidates"], 3
        )

    def test_seed_variation(self):

        report = self.generate([
            "REVIEW_REQUIRED",
            "REVIEW_REQUIRED",
            "EXACT_MATCH"
        ])

        self.assertEqual(
            [
                item["seed_offset"]
                for item in report["candidates"]
            ],
            [10000, 20000, 30000]
        )

        self.assertEqual(
            [
                item["seed"]
                for item in report["candidates"]
            ],
            [11101, 21101, 31101]
        )

    def test_original_episode_preserved(self):

        before = snapshot(self.episode)

        self.generate(["EXACT_MATCH"])

        self.assertEqual(
            before, snapshot(self.episode)
        )

    def test_no_automatic_approval(self):

        self.generate(["EXACT_MATCH"])

        self.assertFalse(
            (self.workspace
             / "approved_candidate.json").exists()
        )

    def test_manual_approval_required(self):

        self.generate(["EXACT_MATCH"])

        with self.assertRaises(ValueError):

            approve_candidate(
                self.workspace,
                "candidate_001"
            )

    def test_successful_manual_approval(self):

        self.generate(["EXACT_MATCH"])

        approval = approve_candidate(
            self.workspace,
            "candidate_001",
            manual_confirmation=True
        )

        self.assertTrue(approval["approved"])

        self.assertFalse(
            approval["replacement_applied"]
        )

        self.assertEqual(
            approval["manual_review"],
            "APPROVED_BY_USER"
        )

        self.assertEqual(
            approval["audio_sha256"],
            sha256(Path(approval["audio"]))
        )

    def test_duplicate_approval_blocked(self):

        self.generate(["EXACT_MATCH"])

        approve_candidate(
            self.workspace,
            "candidate_001",
            manual_confirmation=True
        )

        with self.assertRaises(FileExistsError):

            approve_candidate(
                self.workspace,
                "candidate_001",
                manual_confirmation=True
            )

    def test_modified_candidate_blocked(self):

        self.generate(["EXACT_MATCH"])

        audio = (
            self.workspace / "candidate_001"
            / "line_1_raw.wav"
        )

        audio.write_bytes(b"modified audio")

        with self.assertRaises(ValueError):

            approve_candidate(
                self.workspace,
                "candidate_001",
                manual_confirmation=True
            )

    def test_modified_source_story_blocked(self):

        self.generate(["EXACT_MATCH"])

        (self.episode / "story.json").write_text(
            "{}"
        )

        with self.assertRaises(ValueError):

            approve_candidate(
                self.workspace,
                "candidate_001",
                manual_confirmation=True
            )

    def test_modified_source_audio_blocked(self):

        self.generate(["EXACT_MATCH"])

        (self.episode / "audio/line_1.wav").write_bytes(
            b"modified source"
        )

        with self.assertRaises(ValueError):

            approve_candidate(
                self.workspace,
                "candidate_001",
                manual_confirmation=True
            )

    def test_failed_generation_is_bounded(self):

        report = self.manager(
            [],
            runner=self.failed_runner
        ).generate_candidates(
            self.episode,
            self.workspace,
            line_index=1,
            max_candidates=3
        )

        self.assertEqual(len(self.calls), 3)

        self.assertEqual(
            report["status"],
            "NO_USABLE_CANDIDATE"
        )

        self.assertEqual(
            report["usable_candidates"], 0
        )

    def test_no_speech_candidate_rejected(self):

        report = self.generate(
            ["NO_SPEECH_DETECTED"] * 3
        )

        self.assertEqual(
            report["status"],
            "NO_USABLE_CANDIDATE"
        )

        with self.assertRaises(ValueError):

            approve_candidate(
                self.workspace,
                "candidate_001",
                manual_confirmation=True
            )

    def test_invalid_candidate_count(self):

        for count in (0, -1, 6, 100):

            with self.subTest(count=count):

                with self.assertRaises(ValueError):

                    self.generate(
                        [],
                        max_candidates=count
                    )

        self.assertFalse(self.workspace.exists())

    def test_invalid_dialogue_index(self):

        for index in (-1, 2, 100):

            with self.subTest(index=index):

                with self.assertRaises(ValueError):

                    self.manager([]).generate_candidates(
                        self.episode,
                        self.workspace,
                        line_index=index
                    )

    def test_invalid_seed_offset(self):

        for seed in (-1, 960001):

            with self.subTest(seed=seed):

                with self.assertRaises(ValueError):

                    self.generate(
                        [],
                        seed_start=seed
                    )

    def test_existing_workspace_protected(self):

        self.workspace.mkdir()

        sentinel = self.workspace / "protected.txt"

        sentinel.write_text("preserve")

        with self.assertRaises(FileExistsError):

            self.generate([])

        self.assertEqual(
            sentinel.read_text(), "preserve"
        )

    def test_unsafe_workspace_rejected(self):

        for workspace in (
            self.episode,
            self.episode / "regeneration",
            self.root
        ):

            with self.subTest(workspace=workspace):

                with self.assertRaises(ValueError):

                    self.manager([]).generate_candidates(
                        self.episode,
                        workspace,
                        line_index=1
                    )

    def test_invalid_candidate_name(self):

        self.generate(["EXACT_MATCH"])

        with self.assertRaises(ValueError):

            approve_candidate(
                self.workspace,
                "../candidate_001",
                manual_confirmation=True
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
