import unittest

from studio.services.casting_recommendation import (
    recommend_characters
)

from studio.services.character_registry import (
    available_characters
)


class CastingRecommendationTests(unittest.TestCase):

    def setUp(self):

        self.characters = available_characters()

        self.speakers = [
            {"id": "A", "name": "Speaker A"},
            {"id": "B", "name": "Speaker B"}
        ]

    def recommend(self, environment, speakers=None):

        return recommend_characters(
            {"environment": environment},
            speakers or self.speakers,
            self.characters
        )

    def test_classroom(self):

        result = self.recommend("classroom")

        self.assertEqual(
            result["A"]["character_id"], "teacher_01"
        )

        self.assertEqual(
            result["B"]["character_id"], "student_01"
        )

    def test_gaming_room(self):

        result = self.recommend("gaming_room")

        self.assertEqual(
            result["A"]["character_id"], "gamer_01"
        )

    def test_hospital(self):

        result = self.recommend("hospital")

        self.assertEqual(
            result["A"]["character_id"], "doctor_01"
        )

    def test_office(self):

        result = self.recommend("office")

        self.assertEqual(
            result["A"]["character_id"], "businessman_01"
        )

        self.assertEqual(
            result["B"]["character_id"], "developer_01"
        )

    def test_explicit_roles(self):

        result = self.recommend(
            "classroom",
            [
                {"id": "A", "name": "Student"},
                {"id": "B", "name": "Teacher"}
            ]
        )

        self.assertEqual(
            result["A"]["character_id"], "student_01"
        )

        self.assertEqual(
            result["B"]["character_id"], "teacher_01"
        )

    def test_duplicate_prevention(self):

        result = self.recommend(
            "classroom",
            [
                {"id": "A", "name": "Teacher"},
                {"id": "B", "name": "Teacher"}
            ]
        )

        self.assertNotEqual(
            result["A"]["character_id"],
            result["B"]["character_id"]
        )

    def test_missing_asset(self):

        characters = [
            c for c in self.characters
            if c["id"] != "teacher_01"
        ]

        result = recommend_characters(
            {"environment": "classroom"},
            self.speakers,
            characters
        )

        self.assertNotEqual(
            result["A"]["character_id"], "teacher_01"
        )

        self.assertEqual(
            result["B"]["character_id"], "student_01"
        )

    def test_insufficient_characters(self):

        with self.assertRaises(ValueError):

            recommend_characters(
                {"environment": "classroom"},
                self.speakers,
                self.characters[:1]
            )

    def test_unknown_environment(self):

        result = self.recommend("unknown")

        self.assertNotEqual(
            result["A"]["character_id"],
            result["B"]["character_id"]
        )

    def test_all_character_templates(self):

        for character in self.characters:

            result = self.recommend(
                "unknown",
                [
                    {
                        "id": "A",
                        "name": character["name"]
                    },
                    {"id": "B", "name": "Speaker B"}
                ]
            )

            self.assertEqual(
                result["A"]["character_id"],
                character["id"]
            )

    def test_deterministic_recommendation(self):

        self.assertEqual(
            self.recommend("classroom"),
            self.recommend("classroom")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
