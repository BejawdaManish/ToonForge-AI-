import unittest

from body_profile_engine import (
    BODY_PROFILES,
    CHARACTER_PROFILES,
    get_body_profile,
    resolve_body_profile,
    validate_body_profile,
)


class BodyProfileTests(unittest.TestCase):

    def test_profile_count(self):
        self.assertEqual(len(BODY_PROFILES), 5)

    def test_character_count(self):
        self.assertEqual(len(CHARACTER_PROFILES), 11)

    def test_all_profiles_valid(self):
        for profile in BODY_PROFILES.values():
            self.assertTrue(validate_body_profile(profile))

    def test_all_characters_valid(self):
        for character in CHARACTER_PROFILES:
            result = resolve_body_profile(character)
            self.assertTrue(
                validate_body_profile(result["parameters"])
            )

    def test_athlete(self):
        self.assertEqual(
            resolve_body_profile("athlete_01")["name"],
            "athletic"
        )

    def test_teacher(self):
        self.assertEqual(
            resolve_body_profile("teacher_01")["name"],
            "broad"
        )

    def test_tall_student(self):
        self.assertEqual(
            resolve_body_profile("tall_student_01")["name"],
            "slim"
        )

    def test_unknown_character(self):
        self.assertEqual(
            resolve_body_profile("unknown")["name"],
            "balanced"
        )

    def test_override(self):
        self.assertEqual(
            resolve_body_profile(
                "teacher_01", "slim"
            )["name"],
            "slim"
        )

    def test_independent_copy(self):
        profile = get_body_profile("balanced")
        profile["shoulder_width"] = 1.3

        self.assertEqual(
            get_body_profile("balanced")["shoulder_width"],
            1.0
        )

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            get_body_profile("invalid")

    def test_invalid_range(self):
        profile = get_body_profile("balanced")
        profile["shoulder_width"] = 2.0

        with self.assertRaises(ValueError):
            validate_body_profile(profile)

    def test_missing_field(self):
        profile = get_body_profile("balanced")
        del profile["waist_width"]

        with self.assertRaises(ValueError):
            validate_body_profile(profile)


if __name__ == "__main__":
    unittest.main(verbosity=2)
