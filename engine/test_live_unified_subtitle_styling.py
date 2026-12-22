import json
import hashlib
import unittest

from pathlib import Path
from copy import deepcopy

from unified_subtitle_styling_engine import (
    build_episode_subtitle_styling
)

from subtitle_styling_integrity_validator import (
    validate_subtitle_styling
)


ROOT = Path("outputs/subtitle_verification")
EPISODE = Path("outputs/episodes/009_repaired")


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def snapshot_episode():

    return {
        str(path.relative_to(EPISODE)):
        hashlib.sha256(path.read_bytes()).hexdigest()

        for path in EPISODE.rglob("*")
        if path.is_file()
    }


class UnifiedStylingTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.words = read_json(
            ROOT / "episode_009_word_timing.json"
        )

        cls.segments = read_json(
            ROOT / "episode_009_segmentation.json"
        )

        cls.timeline = read_json(
            EPISODE / "audio/timeline.json"
        )

        cls.before = snapshot_episode()

        cls.styles = {}

        for name in (
            "classic",
            "karaoke",
            "speaker",
            "viral",
            "cinematic"
        ):

            cls.styles[name] = build_episode_subtitle_styling(
                cls.words,
                cls.segments,
                cls.timeline,
                style_name=name
            )

    @classmethod
    def tearDownClass(cls):

        if cls.before != snapshot_episode():
            raise AssertionError("Production files modified")

    def validate(self, report, name="karaoke"):

        return validate_subtitle_styling(
            report,
            self.words,
            self.segments,
            self.timeline,
            style_name=name
        )

    def test_all_styles(self):

        for name, report in self.styles.items():

            with self.subTest(style=name):

                result = self.validate(report, name)
                self.assertTrue(result["valid"])

    def test_dialogue_count(self):

        for report in self.styles.values():
            self.assertEqual(report["total_dialogues"], 6)

    def test_segment_count(self):

        for report in self.styles.values():
            self.assertEqual(report["total_segments"], 6)

    def test_all_layouts_fitted(self):

        for report in self.styles.values():
            self.assertEqual(report["invalid_layouts"], 0)

    def test_karaoke_highlighting(self):

        self.assertEqual(
            self.styles["karaoke"]["highlighted_words"], 5
        )

    def test_viral_highlighting(self):

        self.assertEqual(
            self.styles["viral"]["highlighted_words"], 5
        )

    def test_static_styles(self):

        for name in ("classic", "speaker", "cinematic"):
            self.assertEqual(
                self.styles[name]["highlighted_words"], 0
            )

    def test_unverified_fallback(self):

        for entry in self.styles["karaoke"]["entries"]:

            if entry["index"] != 1:

                for segment in entry["segments"]:

                    self.assertEqual(
                        segment["highlighting"]["highlights"], []
                    )

    def test_viral_animation(self):

        self.assertEqual(
            self.styles["viral"]["animated_segments"], 6
        )

    def test_cinematic_animation(self):

        self.assertEqual(
            self.styles["cinematic"]["animated_segments"], 6
        )

    def test_classic_animation(self):

        self.assertEqual(
            self.styles["classic"]["animated_segments"], 0
        )

    def test_punchline(self):

        for report in self.styles.values():

            self.assertTrue(
                report["entries"][-1]["punchline"]
            )

    def test_review_preservation(self):

        for report in self.styles.values():

            self.assertEqual(
                report["review_required_dialogues"], 6
            )

    def test_text_tampering(self):

        report = deepcopy(self.styles["karaoke"])

        report["entries"][0]["subtitle"] = "Wrong text"

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_timing_tampering(self):

        report = deepcopy(self.styles["karaoke"])

        report["entries"][0]["segments"][0]["start_frame"] += 1

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_highlight_tampering(self):

        report = deepcopy(self.styles["karaoke"])

        report["entries"][1]["segments"][0][
            "highlighting"
        ]["highlights"][0]["start_frame"] += 1

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_color_tampering(self):

        report = deepcopy(self.styles["karaoke"])

        report["entries"][0]["segments"][0][
            "style"
        ]["primary_color"] = "#000000"

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_animation_tampering(self):

        report = deepcopy(self.styles["viral"])

        report["entries"][0]["segments"][0][
            "animation"
        ]["keyframes"][0]["scale"] = 200

        with self.assertRaises(ValueError):
            self.validate(report, "viral")

    def test_position_tampering(self):

        report = deepcopy(self.styles["karaoke"])

        report["entries"][0]["segments"][0][
            "positioning"
        ]["bounds"]["left"] = -100

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_audio_identity_tampering(self):

        report = deepcopy(self.styles["karaoke"])

        report["entries"][0]["audio_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_upstream_mismatch(self):

        segments = deepcopy(self.segments)
        segments["timeline_sha256"] = "0" * 64

        with self.assertRaises(ValueError):

            build_episode_subtitle_styling(
                self.words,
                segments,
                self.timeline
            )

    def test_timeline_mismatch(self):

        timeline = deepcopy(self.timeline)
        timeline[0]["text"] = "Wrong dialogue"

        with self.assertRaises(ValueError):

            build_episode_subtitle_styling(
                self.words,
                self.segments,
                timeline
            )

    def test_production_approval_tampering(self):

        report = deepcopy(self.styles["karaoke"])
        report["production_ready"] = True

        with self.assertRaises(ValueError):
            self.validate(report)

    def test_deterministic_output(self):

        result = build_episode_subtitle_styling(
            self.words,
            self.segments,
            self.timeline
        )

        self.assertEqual(result, self.styles["karaoke"])

    def test_production_safety(self):

        for report in self.styles.values():

            self.assertFalse(report["production_ready"])
            self.assertFalse(report["render_verified"])
            self.assertFalse(report["timing_modified"])

    def test_input_preservation(self):

        original = deepcopy((
            self.words,
            self.segments,
            self.timeline
        ))

        build_episode_subtitle_styling(
            self.words,
            self.segments,
            self.timeline
        )

        self.assertEqual(
            (self.words, self.segments, self.timeline),
            original
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
