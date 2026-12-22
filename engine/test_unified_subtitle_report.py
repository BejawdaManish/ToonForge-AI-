import unittest
import json

from pathlib import Path
from copy import deepcopy

from unified_subtitle_report_engine import (
    assemble_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode,
    read_json
)


ROOT = Path("outputs/subtitle_verification")

EPISODE = Path("outputs/episodes/009_repaired")


class UnifiedReportTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.protected = snapshot_episode(EPISODE)

        cls.bundle = read_json(
            ROOT / "episode_009_presentation_karaoke.json"
        )

        cls.original = deepcopy(cls.bundle)

        cls.report = assemble_unified_subtitle_report(
            cls.bundle
        )

    def test_status(self):

        self.assertEqual(
            self.report["status"], "PASSED"
        )

    def test_dialogue_count(self):

        self.assertEqual(
            self.report["summary"]["subtitles"], 6
        )

        self.assertEqual(
            len(self.report["entries"]), 6
        )

    def test_segment_count(self):

        self.assertEqual(
            self.report["summary"]["total_segments"], 6
        )

    def test_production_index(self):

        self.assertEqual(
            [entry["index"] for entry in self.report["entries"]],
            list(range(1, 7))
        )

    def test_internal_index(self):

        self.assertEqual(
            [entry["dialogue_index"] for entry in self.report["entries"]],
            list(range(6))
        )

    def test_manual_subtitles(self):

        self.assertEqual(
            self.report["summary"]["manual_subtitles"], 6
        )

    def test_exact_text(self):

        story = read_json(EPISODE / "story.json")

        for entry, line in zip(
            self.report["entries"],
            story["dialogue"]
        ):

            self.assertEqual(
                entry["text"], line["text"]
            )

            self.assertEqual(
                entry["subtitle_text"],
                " ".join(line["subtitle_text"].split())
            )

    def test_audio_identity(self):

        for entry, source in zip(
            self.report["entries"],
            self.bundle["timing"]["entries"]
        ):

            self.assertEqual(
                entry["audio_sha256"],
                source["audio_sha256"]
            )

    def test_verified_highlights(self):

        self.assertEqual(
            self.report["summary"]["highlighted_words"], 5
        )

    def test_fallback_safety(self):

        for entry in self.report["entries"]:

            if not entry["word_level_enabled"]:

                self.assertEqual(
                    entry["segment_count"], 1
                )

                self.assertEqual(
                    entry["segments"][0]["highlighting"]["highlights"],
                    []
                )

    def test_frame_count(self):

        self.assertEqual(
            self.report["summary"]["frames"], 489
        )

    def test_resolution(self):

        self.assertEqual(
            self.report["summary"]["resolution"],
            [720, 1280]
        )

    def test_frame_rate(self):

        self.assertEqual(
            self.report["summary"]["fps"], 30
        )

    def test_nonoverlapping_dialogues(self):

        previous = 0

        for entry in self.report["entries"]:

            self.assertGreaterEqual(
                entry["start"], previous
            )

            previous = entry["end"]

    def test_review_flags(self):

        self.assertEqual(
            self.report["summary"]["review_required_dialogues"],
            6
        )

    def test_source_preservation(self):

        self.assertEqual(
            self.bundle, self.original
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

        self.assertFalse(
            self.report["render_verified"]
        )

    def test_modified_audio_hash(self):

        candidate = deepcopy(self.bundle)

        candidate["styling"]["entries"][1]["audio_sha256"] = "invalid"

        with self.assertRaises(ValueError):

            assemble_unified_subtitle_report(candidate)

    def test_modified_subtitle(self):

        candidate = deepcopy(self.bundle)

        candidate["styling"]["entries"][1]["subtitle"] = "Invalid"

        with self.assertRaises(ValueError):

            assemble_unified_subtitle_report(candidate)

    def test_modified_frame(self):

        candidate = deepcopy(self.bundle)

        candidate["styling"]["entries"][1]["segments"][0]["start_frame"] += 1

        with self.assertRaises(ValueError):

            assemble_unified_subtitle_report(candidate)

    def test_missing_dialogue(self):

        candidate = deepcopy(self.bundle)

        candidate["styling"]["entries"].pop()

        with self.assertRaises(ValueError):

            assemble_unified_subtitle_report(candidate)

    def test_modified_timeline_hash(self):

        candidate = deepcopy(self.bundle)

        candidate["segmentation"]["timeline_sha256"] = "invalid"

        with self.assertRaises(ValueError):

            assemble_unified_subtitle_report(candidate)

    def test_modified_highlight(self):

        candidate = deepcopy(self.bundle)

        candidate["styling"]["entries"][1]["segments"][0]["highlighting"]["highlights"][0]["word"] = "Invalid"

        with self.assertRaises(ValueError):

            assemble_unified_subtitle_report(candidate)

    def test_deterministic_output(self):

        self.assertEqual(
            self.report,
            assemble_unified_subtitle_report(self.bundle)
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        UnifiedReportTests
    )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    if not result.wasSuccessful():
        raise SystemExit(1)

    report = UnifiedReportTests.report

    destination = ROOT / "episode_009_unified_subtitle_report.json"

    destination.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("=" * 65)
    print("UNIFIED SUBTITLE REPORT SUMMARY")
    print("=" * 65)

    for key, value in report["summary"].items():

        print(key.upper() + ":", value)

    print("PRODUCTION_READY:", report["production_ready"])
    print("RENDER_VERIFIED:", report["render_verified"])
    print("REPORT:", destination)
    print("UNIFIED SUBTITLE REPORT SUCCESS")
