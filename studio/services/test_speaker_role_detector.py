import unittest

from speaker_role_detector import (
    find_role,
    detect_speaker_roles
)


class RoleDetectionTests(unittest.TestCase):

    def setUp(self):

        self.speakers = [
            {"id": "A", "name": "Speaker A"},
            {"id": "B", "name": "Speaker B"}
        ]

    def test_classroom(self):

        result = detect_speaker_roles(
            {"environment": "classroom"},
            self.speakers
        )

        self.assertEqual(result["A"]["role"], "teacher")
        self.assertEqual(result["B"]["role"], "student")

    def test_gaming_room(self):

        result = detect_speaker_roles(
            {"environment": "gaming_room"},
            self.speakers
        )

        self.assertEqual(result["A"]["role"], "gamer")

    def test_hospital(self):

        result = detect_speaker_roles(
            {"environment": "hospital"},
            self.speakers
        )

        self.assertEqual(result["A"]["role"], "doctor")

    def test_office(self):

        result = detect_speaker_roles(
            {"environment": "office"},
            self.speakers
        )

        self.assertEqual(result["A"]["role"], "businessman")
        self.assertEqual(result["B"]["role"], "developer")

    def test_specific_role(self):

        self.assertEqual(
            find_role("College Student"),
            "college_student"
        )

    def test_explicit_role_priority(self):

        speakers = [
            {"id": "A", "name": "Student"},
            {"id": "B", "name": "Teacher"}
        ]

        result = detect_speaker_roles(
            {"environment": "classroom"},
            speakers
        )

        self.assertEqual(result["A"]["role"], "student")
        self.assertEqual(result["B"]["role"], "teacher")

    def test_unknown_environment(self):

        result = detect_speaker_roles(
            {"environment": "unknown"},
            self.speakers
        )

        self.assertNotEqual(
            result["A"]["character_id"],
            result["B"]["character_id"]
        )

    def test_word_boundary(self):

        self.assertIsNone(find_role("doctorate"))

    def test_case_insensitive(self):

        self.assertEqual(find_role("TEACHER"), "teacher")

    def test_all_character_roles(self):

        roles = [
            "teacher", "student", "college student",
            "tall student", "doctor", "developer",
            "scientist", "businessman", "gamer",
            "athlete", "traveller"
        ]

        for role in roles:
            self.assertIsNotNone(find_role(role))


if __name__ == "__main__":
    unittest.main(verbosity=2)
