import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy

from test_multiple_segment_integration import (
    MockLongDialogueVerifier
)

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


class MultilingualIntegrationTests(unittest.TestCase):

    def build_fixture(
        self,
        text,
        language,
        mode,
        manual=None
    ):

        with TemporaryDirectory() as workspace:

            episode = Path(workspace) / "language_fixture"

            audio = episode / "audio"

            audio.mkdir(parents=True)

            line = {
                "speaker": "A",
                "text": text,
                "emotion": "neutral"
            }

            if manual is not None:

                line["subtitle_text"] = manual

            story = {
                "title": "Language Integration",
                "environment": "classroom",
                "dialogue": [line]
            }

            timeline = [{
                "index": 0,
                "speaker": "A",
                "text": text,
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
                b"synthetic-language-integration-audio"
            )

            for path, data in (
                (episode / "story.json", story),
                (audio / "timeline.json", timeline),
                (audio / "audio_manifest.json", manifest)
            ):

                path.write_text(
                    json.dumps(data, ensure_ascii=False),
                    encoding="utf-8"
                )

            protected = snapshot_episode(episode)

            sync = synchronize_episode(
                episode,
                language=language,
                verifier=MockLongDialogueVerifier()
            )

            original_sync = deepcopy(sync)

            report = build_unified_subtitle_report(
                episode,
                sync,
                language=language,
                mode=mode,
                style="karaoke"
            )

            validation = validate_unified_subtitle_report(
                episode,
                sync,
                report,
                language=language,
                mode=mode,
                style="karaoke"
            )

            self.assertTrue(validation["valid"])

            self.assertEqual(
                snapshot_episode(episode),
                protected
            )

            self.assertEqual(sync, original_sync)

            self.assertFalse(report["production_ready"])

            self.assertFalse(report["render_verified"])

            self.assertEqual(
                report["summary"]["subtitles"], 1
            )

            self.assertEqual(
                report["summary"]["invalid_layouts"], 0
            )

            entry = report["entries"][0]

            self.assertEqual(entry["text"], text)

            reconstructed = " ".join(
                " ".join(
                    segment["formatted_text"].split()
                )
                for segment in entry["segments"]
            )

            self.assertEqual(
                reconstructed,
                " ".join(entry["subtitle_text"].split())
            )

            if not entry["word_level_enabled"]:

                self.assertEqual(entry["segment_count"], 1)

                self.assertEqual(
                    report["summary"]["highlighted_words"], 0
                )

            print(
                "\nLANGUAGE:", language,
                "| MODE:", mode,
                "| TIMING:", entry["timing_mode"],
                "| SUBTITLE:", entry["subtitle_text"]
            )

            return report

    def test_english(self):

        report = self.build_fixture(
            "Hello everyone",
            "en",
            "english"
        )

        self.assertEqual(
            report["entries"][0]["subtitle_text"],
            "Hello everyone"
        )

        self.assertTrue(
            report["entries"][0]["word_level_enabled"]
        )

    def test_hindi(self):

        text = "नमस्ते दोस्तों"

        report = self.build_fixture(
            text,
            "hi",
            "hindi"
        )

        self.assertEqual(
            report["entries"][0]["subtitle_text"],
            text
        )

    def test_automatic_hinglish(self):

        report = self.build_fixture(
            "तुम्हारे नंबर कितने आए?",
            "hi",
            "hinglish"
        )

        self.assertTrue(
            report["entries"][0]["subtitle_text"].isascii()
        )

        self.assertEqual(
            report["summary"]["automatic_subtitles"], 1
        )

    def test_manual_hinglish(self):

        report = self.build_fixture(
            "सर मेरे पापा का गुस्सा।",
            "hi",
            "hinglish",
            manual="Sir, mere papa ka gussa."
        )

        self.assertEqual(
            report["entries"][0]["subtitle_text"],
            "Sir, mere papa ka gussa."
        )

        self.assertEqual(
            report["summary"]["manual_subtitles"], 1
        )

    def test_manual_mismatch_fallback(self):

        report = self.build_fixture(
            "सर मेरे पापा का गुस्सा।",
            "hi",
            "hinglish",
            manual="Sir, mere papa ka result."
        )

        self.assertFalse(
            report["entries"][0]["word_level_enabled"]
        )

        self.assertEqual(
            report["summary"]["highlighted_words"], 0
        )

    def test_automatic_english_mode(self):

        report = self.build_fixture(
            "Hello everyone",
            "en",
            "auto"
        )

        self.assertEqual(
            report["subtitle_mode"], "english"
        )

    def test_automatic_hindi_mode(self):

        report = self.build_fixture(
            "नमस्ते दोस्तों",
            "hi",
            "auto"
        )

        self.assertEqual(
            report["subtitle_mode"], "hindi"
        )

    def test_automatic_manual_mode(self):

        report = self.build_fixture(
            "नमस्ते दोस्तों",
            "hi",
            "auto",
            manual="Namaste dosto"
        )

        self.assertEqual(
            report["subtitle_mode"], "hinglish"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
