import unittest

from story_quality_scoring_engine import (
    QUALITY_WEIGHTS,
    evaluate_quality
)


class StoryQualityTests(unittest.TestCase):

    def make_scores(self, value=9):
        return {
            key: value
            for key in QUALITY_WEIGHTS
        }

    def test_total_weights(self):
        self.assertEqual(
            sum(QUALITY_WEIGHTS.values()), 100
        )

    def test_nine_criteria(self):
        self.assertEqual(len(QUALITY_WEIGHTS), 9)

    def test_perfect_story(self):
        result = evaluate_quality(self.make_scores(10))
        self.assertEqual(result["quality_score"], 100)
        self.assertTrue(result["approved"])

    def test_good_story(self):
        result = evaluate_quality(self.make_scores(9))
        self.assertEqual(result["quality_score"], 90)
        self.assertTrue(result["approved"])

    def test_threshold_story(self):
        result = evaluate_quality(self.make_scores(8))
        self.assertEqual(result["quality_score"], 80)
        self.assertTrue(result["approved"])

    def test_average_story(self):
        result = evaluate_quality(self.make_scores(5))
        self.assertFalse(result["approved"])

    def test_weak_punchline(self):
        scores = self.make_scores(10)
        scores["punchline"] = 7
        self.assertFalse(
            evaluate_quality(scores)["approved"]
        )

    def test_weak_hook(self):
        scores = self.make_scores(10)
        scores["opening_hook"] = 7
        self.assertFalse(
            evaluate_quality(scores)["approved"]
        )

    def test_weak_dialogue(self):
        scores = self.make_scores(10)
        scores["natural_english"] = 7
        self.assertFalse(
            evaluate_quality(scores)["approved"]
        )

    def test_repetition_penalty(self):
        result = evaluate_quality(
            self.make_scores(10),
            repetition=["Repeated dialogue"]
        )
        self.assertEqual(
            result["scores"]["dialogue_progression"], 4
        )
        self.assertFalse(result["approved"])

    def test_premature_punchline(self):
        result = evaluate_quality(
            self.make_scores(10),
            premature=["Premature punchline"]
        )
        self.assertEqual(
            result["scores"]["punchline"], 4
        )
        self.assertFalse(result["approved"])

    def test_invalid_score(self):
        scores = self.make_scores()
        scores["comedy"] = 11
        with self.assertRaises(ValueError):
            evaluate_quality(scores)

    def test_missing_criterion(self):
        scores = self.make_scores()
        del scores["punchline"]
        with self.assertRaises(ValueError):
            evaluate_quality(scores)

    def test_boolean_score(self):
        scores = self.make_scores()
        scores["comedy"] = True
        with self.assertRaises(ValueError):
            evaluate_quality(scores)

    def test_original_scores_preserved(self):
        scores = self.make_scores(10)
        evaluate_quality(
            scores,
            premature=["Repeated punchline"]
        )
        self.assertEqual(scores["punchline"], 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
