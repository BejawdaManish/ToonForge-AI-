import unittest

from studio.services.voice_recommendation import (
    recommend_voices
)


class VoiceRecommendationTests(unittest.TestCase):

    def setUp(self):

        self.speakers = [
            {"id": "A", "name": "Speaker A"},
            {"id": "B", "name": "Speaker B"}
        ]

    def test_english(self):

        result = recommend_voices(self.speakers, "en")

        self.assertEqual(
            result["A"]["voice_model"],
            "en_US-ryan-medium"
        )

        self.assertEqual(
            result["B"]["voice_model"],
            "en_US-lessac-medium"
        )

    def test_hindi(self):

        result = recommend_voices(self.speakers, "hi")

        self.assertEqual(
            result["A"]["voice_model"],
            "hi_IN-pratham-medium"
        )

        self.assertEqual(
            result["B"]["voice_model"],
            "hi_IN-priyamvada-medium"
        )

    def test_indic_parler(self):

        result = recommend_voices(
            self.speakers, "hi", "indic-parler"
        )

        self.assertEqual(
            result["A"]["voice_model"], "Aman"
        )

        self.assertEqual(
            result["B"]["voice_model"], "Rani"
        )

    def test_explicit_preference(self):

        speakers = [
            {"id": "A", "voice_gender": "female"},
            {"id": "B", "voice_gender": "male"}
        ]

        result = recommend_voices(speakers, "en")

        self.assertEqual(
            result["A"]["voice_model"],
            "en_US-lessac-medium"
        )

        self.assertEqual(
            result["B"]["voice_model"],
            "en_US-ryan-medium"
        )

    def test_duplicate_prevention(self):

        speakers = [
            {"id": "A", "voice_gender": "male"},
            {"id": "B", "voice_gender": "male"}
        ]

        result = recommend_voices(speakers, "en")

        self.assertNotEqual(
            result["A"]["voice_model"],
            result["B"]["voice_model"]
        )

    def test_indic_english_rejected(self):

        with self.assertRaises(ValueError):

            recommend_voices(
                self.speakers, "en", "indic-parler"
            )

    def test_missing_voices(self):

        with self.assertRaises(ValueError):

            recommend_voices(
                self.speakers, "en", voices=[]
            )

    def test_language_filtering(self):

        voices = [
            {
                "id": "hi_IN-pratham-medium",
                "language": "hi",
                "available": True
            }
        ]

        with self.assertRaises(ValueError):

            recommend_voices(
                self.speakers, "en", voices=voices
            )

    def test_duplicate_speaker_ids(self):

        with self.assertRaises(ValueError):

            recommend_voices(
                [{"id": "A"}, {"id": "A"}],
                "en"
            )

    def test_invalid_backend(self):

        with self.assertRaises(ValueError):

            recommend_voices(
                self.speakers, "en", "unknown"
            )

    def test_deterministic(self):

        self.assertEqual(
            recommend_voices(self.speakers, "en"),
            recommend_voices(self.speakers, "en")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
