import json
import unittest

from pathlib import Path
from copy import deepcopy

from unified_presentation_timing_engine import (
    build_presentation_timing,
    adapt_presentation_timing,
    snapshot_episode
)

from unified_word_subtitle_timing_engine import (
    build_episode_word_timing
)

from subtitle_priority_engine import (
    resolve_episode_subtitles
)


EPISODE = Path("outputs/episodes/009_repaired")

OUTPUT = Path("outputs/subtitle_verification")


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


class PresentationTimingTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.protected = snapshot_episode(EPISODE)

        cls.sync = read_json(
            OUTPUT / "episode_009_unified_synchronization.json"
        )

        cls.original_sync = deepcopy(cls.sync)

        cls.story = read_json(
            EPISODE / "story.json"
        )

        cls.timeline = read_json(
            EPISODE / "audio/timeline.json"
        )

        cls.upstream = build_episode_word_timing(
            EPISODE,
            cls.sync
        )

        cls.report = build_presentation_timing(
            EPISODE,
            cls.sync,
            language="hi"
        )

        cls.priority = resolve_episode_subtitles(
            cls.story,
            cls.timeline,
            language="hi",
            mode="hinglish"
        )

    def adapt(self, source, presentation, timeline):

        return adapt_presentation_timing(
            source,
            presentation,
            timeline,
            self.upstream["fps"],
            self.upstream["total_frames"]
        )

    def test_report_status(self):

        self.assertEqual(
            self.report["status"], "PASSED"
        )

    def test_mode_detection(self):

        self.assertEqual(
            self.report["subtitle_mode"], "hinglish"
        )

    def test_dialogue_count(self):

        self.assertEqual(
            self.report["total_dialogues"], 6
        )

    def test_manual_priority(self):

        self.assertEqual(
            self.report["manual_subtitles"], 6
        )

    def test_no_unnecessary_transliteration(self):

        self.assertEqual(
            self.report["automatic_subtitles"], 0
        )

        self.assertEqual(
            self.report["automatic_transliteration_reports"],
            []
        )

    def test_exact_manual_text(self):

        for entry, line in zip(
            self.report["entries"],
            self.story["dialogue"]
        ):

            self.assertEqual(
                entry["subtitle"],
                " ".join(line["subtitle_text"].split())
            )

    def test_spoken_text_preserved(self):

        for entry, line in zip(
            self.report["entries"],
            self.story["dialogue"]
        ):

            self.assertEqual(
                entry["source"], line["text"]
            )

    def test_verified_dialogue_count(self):

        self.assertEqual(
            self.report["word_level_dialogues"], 1
        )

    def test_fallback_dialogue_count(self):

        self.assertEqual(
            self.report["fallback_dialogues"], 5
        )

    def test_verified_word_count(self):

        self.assertEqual(
            self.report["total_timed_words"], 5
        )

    def test_audio_identity(self):

        for old, new in zip(
            self.upstream["entries"],
            self.report["entries"]
        ):

            self.assertEqual(
                old["audio_sha256"],
                new["audio_sha256"]
            )

    def test_verified_frame_preservation(self):

        old = self.upstream["entries"][1]

        new = self.report["entries"][1]

        for original, updated in zip(
            old["frame_words"],
            new["frame_words"]
        ):

            for key in original:

                if key not in {"word", "subtitle_word"}:

                    self.assertEqual(
                        original[key], updated[key]
                    )

    def test_fallback_safety(self):

        for entry in self.report["entries"]:

            if not entry["word_level_enabled"]:

                self.assertEqual(
                    entry["frame_words"], []
                )

                self.assertTrue(
                    entry["review_required"]
                )

                self.assertEqual(
                    entry["timing_source"],
                    "dialogue_timeline"
                )

    def test_mismatched_manual_word(self):

        presentation = deepcopy(
            self.priority["entries"][1]
        )

        presentation["subtitle_text"] = (
            "Sir, mere papa ka result."
        )

        result = self.adapt(
            self.upstream["entries"][1],
            presentation,
            self.timeline[1]
        )

        self.assertFalse(
            result["word_level_enabled"]
        )

        self.assertEqual(
            result["frame_words"], []
        )

    def test_speaker_mismatch(self):

        presentation = deepcopy(
            self.priority["entries"][1]
        )

        presentation["speaker"] = "invalid"

        with self.assertRaises(ValueError):

            self.adapt(
                self.upstream["entries"][1],
                presentation,
                self.timeline[1]
            )

    def test_invalid_upstream_validation(self):

        source = deepcopy(
            self.upstream["entries"][1]
        )

        source["validation"]["valid"] = False

        with self.assertRaises(ValueError):

            self.adapt(
                source,
                self.priority["entries"][1],
                self.timeline[1]
            )

    def test_no_stale_validation(self):

        for entry in self.report["entries"]:

            self.assertNotIn("validation", entry)

            self.assertNotIn("grouping", entry)

            self.assertTrue(
                entry["presentation_validation"]["valid"]
            )

    def test_nonoverlapping_frames(self):

        previous_end = 0

        for entry in self.report["entries"]:

            self.assertGreaterEqual(
                entry["start_frame"],
                previous_end
            )

            previous_end = entry["end_frame_exclusive"]

    def test_synchronization_preserved(self):

        self.assertEqual(
            self.sync, self.original_sync
        )

    def test_protected_files(self):

        self.assertEqual(
            snapshot_episode(EPISODE),
            self.protected
        )

    def test_production_safety(self):

        self.assertFalse(
            self.report["production_ready"]
        )

        for entry in self.report["entries"]:

            self.assertFalse(
                entry["production_ready"]
            )

    def test_deterministic_output(self):

        repeated = build_presentation_timing(
            EPISODE,
            self.sync,
            language="hi"
        )

        self.assertEqual(
            self.report, repeated
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        PresentationTimingTests
    )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    if not result.wasSuccessful():
        raise SystemExit(1)

    report = PresentationTimingTests.report

    destination = OUTPUT / "episode_009_presentation_timing.json"

    destination.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("=" * 65)
    print("PRESENTATION TIMING INTEGRATION SUMMARY")
    print("=" * 65)

    for key in (
        "episode",
        "subtitle_mode",
        "total_dialogues",
        "manual_subtitles",
        "automatic_subtitles",
        "word_level_dialogues",
        "fallback_dialogues",
        "total_timed_words",
        "protected_files",
        "production_ready",
        "status"
    ):

        print(key.upper() + ":", report[key])

    print("REPORT:", destination)

    print("PRESENTATION TIMING INTEGRATION SUCCESS")
