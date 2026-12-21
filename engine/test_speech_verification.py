import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace

from speech_normalization_engine import (
    normalize_speech_text,
    compact_speech_text
)

from speech_metrics_engine import (
    calculate_wer,
    calculate_cer,
    edit_distance
)

from speech_alignment_engine import align_speech

from speech_verification_engine import (
    SpeechVerificationEngine
)


class MockWhisper:

    def __init__(self, text):
        self.text = text

    def transcribe(self, audio, **kwargs):
        return iter([
            SimpleNamespace(
                text=self.text,
                words=[]
            )
        ]), SimpleNamespace(duration=2.0)


class SpeechRegressionTests(unittest.TestCase):

    def test_english_normalization(self):
        self.assertEqual(
            normalize_speech_text(" Hello, WORLD! "),
            "hello world"
        )

    def test_hindi_normalization(self):
        self.assertEqual(
            normalize_speech_text("सर मेरे पापा।"),
            "सर मेरे पापा"
        )

    def test_hindi_character_preservation(self):
        self.assertNotEqual(
            normalize_speech_text("डर"),
            normalize_speech_text("दर")
        )

    def test_word_boundary(self):
        self.assertEqual(
            compact_speech_text("सबसे"),
            compact_speech_text("सब से")
        )

    def test_missing_word_preservation(self):
        self.assertNotEqual(
            normalize_speech_text("का"),
            normalize_speech_text("")
        )

    def test_edit_distance(self):
        self.assertEqual(
            edit_distance("kitten", "sitting"), 3
        )

    def test_wer_cases(self):

        cases = [
            ("hello world", "hello world", 0),
            ("hello world", "hello earth", 0.5),
            ("hello world", "hello", 0.5),
            ("hello world", "hello my world", 0.5),
            ("hello world", "", 1),
            ("hello", "hello hello hello", 2),
            ("सर मेरे पापा", "सर पापा", 1/3),
            ("डर रहा हूं", "दर रहा हूं", 1/3)
        ]

        for expected, detected, target in cases:
            with self.subTest(expected=expected,
                              detected=detected):
                self.assertAlmostEqual(
                    calculate_wer(expected, detected),
                    target
                )

    def test_cer_cases(self):
        self.assertEqual(
            calculate_cer("सबसे", "सब से"), 0
        )
        self.assertGreater(
            calculate_cer("डर", "दर"), 0
        )
        self.assertEqual(
            calculate_cer("hello", ""), 1
        )

    def test_empty_reference(self):
        for metric in (calculate_wer, calculate_cer):
            with self.assertRaises(ValueError):
                metric("", "hello")

    def test_alignment(self):

        cases = [
            ("hello world", "hello world", (0, 0, 0)),
            ("hello world", "hello", (0, 1, 0)),
            ("hello world", "hello earth", (1, 0, 0)),
            ("hello world", "hello my world", (0, 0, 1)),
            ("hello world", "", (0, 2, 0)),
            ("सर मेरे पापा का गुस्सा",
             "सर मेरे पापा गुस्सा", (0, 1, 0)),
            ("hello hello", "hello", (0, 1, 0))
        ]

        for expected, detected, target in cases:

            with self.subTest(expected=expected,
                              detected=detected):

                result = align_speech(
                    expected, detected
                )

                self.assertEqual(
                    (
                        result["substitutions"],
                        result["deletions"],
                        result["insertions"]
                    ),
                    target
                )

                self.assertEqual(
                    result["total_errors"],
                    edit_distance(
                        normalize_speech_text(expected).split(),
                        normalize_speech_text(detected).split()
                    )
                )

    def test_verification_decisions(self):

        cases = [
            ("hello world", "hello world", "en",
             "EXACT_MATCH"),
            ("सर मेरे पापा", "सर मेरे पापा", "hi",
             "EXACT_MATCH"),
            ("hello my friend", "hello friend", "en",
             "REVIEW_REQUIRED"),
            ("डर रहा हूं", "दर रहा हूं", "hi",
             "REVIEW_REQUIRED"),
            ("सबसे", "सब से", "hi",
             "REVIEW_REQUIRED"),
            ("hello world", "", "en",
             "NO_SPEECH_DETECTED")
        ]

        with tempfile.TemporaryDirectory() as folder:

            audio = Path(folder) / "mock.wav"
            audio.write_bytes(b"mock audio")

            for expected, detected, language, status in cases:

                with self.subTest(expected=expected,
                                  detected=detected):

                    engine = SpeechVerificationEngine(
                        model=MockWhisper(detected)
                    )

                    result = engine.verify_dialogue(
                        audio, expected, language
                    )

                    self.assertEqual(
                        result["status"], status
                    )

                    self.assertFalse(
                        result["automatic_regeneration_allowed"]
                    )

    def test_invalid_inputs(self):

        engine = SpeechVerificationEngine(
            model=MockWhisper("hello")
        )

        with tempfile.TemporaryDirectory() as folder:

            audio = Path(folder) / "mock.wav"
            audio.write_bytes(b"mock audio")

            with self.assertRaises(ValueError):
                engine.verify_dialogue(
                    audio, "hello", "fr"
                )

            with self.assertRaises(ValueError):
                engine.verify_dialogue(
                    audio, "", "en"
                )

            with self.assertRaises(FileNotFoundError):
                engine.verify_dialogue(
                    Path(folder) / "missing.wav",
                    "hello", "en"
                )

            empty = Path(folder) / "empty.wav"
            empty.touch()

            with self.assertRaises(ValueError):
                engine.verify_dialogue(
                    empty, "hello", "en"
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
