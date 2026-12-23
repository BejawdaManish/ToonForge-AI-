import json
import unittest
import tempfile

from pathlib import Path
from unittest.mock import Mock

from story_candidate_recovery_engine import (
    load_recovery_candidate
)


class CandidateRecoveryTests(unittest.TestCase):

    def setUp(self):

        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

        self.candidate = {
            "attempt": 3,
            "story": {
                "title": "Test Story",
                "environment": "classroom",
                "dialogue": []
            },
            "review": {
                "quality_score": 72.5,
                "approved": False,
                "scores": {},
                "issues": ["Weak punchline"]
            }
        }

    def tearDown(self):
        self.folder.cleanup()

    def save(self):

        path = self.root / "best_story_candidate.json"

        path.write_text(
            json.dumps(self.candidate),
            encoding="utf-8"
        )

    def test_missing_candidate(self):

        self.assertIsNone(
            load_recovery_candidate(self.root, Mock())
        )

    def test_valid_candidate_recovery(self):

        self.save()
        validator = Mock()

        result = load_recovery_candidate(
            self.root, validator
        )

        self.assertEqual(
            result["story"],
            self.candidate["story"]
        )

        validator.assert_called_once()

    def test_quality_score_preserved(self):

        self.save()

        result = load_recovery_candidate(
            self.root, Mock()
        )

        self.assertEqual(
            result["report"]["quality_score"],
            72.5
        )

    def test_manual_review_status(self):

        self.save()

        result = load_recovery_candidate(
            self.root, Mock()
        )

        self.assertEqual(
            result["report"]["status"],
            "MANUAL_REVIEW_REQUIRED"
        )

        self.assertFalse(
            result["report"]["review"]["approved"]
        )

    def test_invalid_story_rejected(self):

        self.save()

        validator = Mock(
            side_effect=ValueError("Invalid story")
        )

        with self.assertRaises(ValueError):
            load_recovery_candidate(
                self.root, validator
            )

    def test_approved_candidate_rejected(self):

        self.candidate["review"]["approved"] = True
        self.save()

        with self.assertRaises(ValueError):
            load_recovery_candidate(
                self.root, Mock()
            )

    def test_corrupted_candidate(self):

        path = self.root / "best_story_candidate.json"
        path.write_text("invalid json", encoding="utf-8")

        with self.assertRaises(ValueError):
            load_recovery_candidate(
                self.root, Mock()
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
