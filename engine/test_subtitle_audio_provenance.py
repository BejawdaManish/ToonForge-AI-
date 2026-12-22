import tempfile
import unittest

from pathlib import Path

from subtitle_audio_provenance_engine import (
    audio_sha256,
    verify_bound_dialogue,
    validate_bound_audio,
    verify_bound_episode,
)


class MockVerifier:

    def verify_dialogue(
        self,
        audio_path,
        expected,
        language="hi"
    ):

        return {
            "expected": expected,
            "transcribed": expected,
            "duration": 1.0,
            "status": "EXACT_MATCH",
            "review_reasons": [],
            "word_timestamps": [
                {
                    "word": expected,
                    "start": 0.1,
                    "end": 0.8,
                    "probability": 0.95,
                }
            ],
        }


class ProvenanceTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)

        self.audio = self.folder / "line_0.wav"
        self.audio.write_bytes(b"original audio")

        self.dialogue = {
            "index": 0,
            "speaker": "A",
            "text": "नमस्ते",
        }

        self.verifier = MockVerifier()

    def tearDown(self):

        self.temp.cleanup()

    def verify(self):

        return verify_bound_dialogue(
            self.verifier,
            self.audio,
            self.dialogue
        )

    def test_hash_length(self):

        self.assertEqual(
            len(audio_sha256(self.audio)), 64
        )

    def test_hash_consistency(self):

        self.assertEqual(
            audio_sha256(self.audio),
            audio_sha256(self.audio)
        )

    def test_bound_verification(self):

        result = self.verify()

        self.assertTrue(
            result["audio_identity_verified"]
        )

        self.assertTrue(result["exact_match"])

    def test_valid_audio(self):

        result = self.verify()

        self.assertTrue(
            validate_bound_audio(result, self.audio)
        )

    def test_modified_audio_rejection(self):

        result = self.verify()

        self.audio.write_bytes(b"modified audio")

        with self.assertRaises(ValueError):

            validate_bound_audio(result, self.audio)

    def test_missing_audio(self):

        self.audio.unlink()

        with self.assertRaises(FileNotFoundError):

            self.verify()

    def test_empty_audio(self):

        self.audio.write_bytes(b"")

        with self.assertRaises(ValueError):

            self.verify()

    def test_missing_fingerprint(self):

        with self.assertRaises(ValueError):

            validate_bound_audio({}, self.audio)

    def test_audio_changed_during_verification(self):

        class ChangingVerifier(MockVerifier):

            def verify_dialogue(
                self, audio_path, expected, language="hi"
            ):

                result = super().verify_dialogue(
                    audio_path, expected, language
                )

                Path(audio_path).write_bytes(
                    b"changed during verification"
                )

                return result

        with self.assertRaises(ValueError):

            verify_bound_dialogue(
                ChangingVerifier(),
                self.audio,
                self.dialogue
            )

    def test_episode_verification(self):

        result = verify_bound_episode(
            self.verifier,
            self.folder,
            [self.dialogue]
        )

        self.assertEqual(result["total_dialogues"], 1)
        self.assertEqual(result["audio_identity_verified"], 1)

    def test_duplicate_dialogue(self):

        with self.assertRaises(ValueError):

            verify_bound_episode(
                self.verifier,
                self.folder,
                [self.dialogue, self.dialogue]
            )

    def test_production_safety(self):

        result = self.verify()

        self.assertFalse(result["production_ready"])

    def test_review_status_preservation(self):

        class ReviewVerifier(MockVerifier):

            def verify_dialogue(
                self, audio_path, expected, language="hi"
            ):

                result = super().verify_dialogue(
                    audio_path, expected, language
                )

                result["status"] = "REVIEW_REQUIRED"

                return result

        result = verify_bound_dialogue(
            ReviewVerifier(),
            self.audio,
            self.dialogue
        )

        self.assertTrue(result["review_required"])
        self.assertTrue(result["audio_identity_verified"])
        self.assertFalse(result["exact_match"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
