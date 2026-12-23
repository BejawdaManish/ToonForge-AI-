import unittest

from production_config import ENVIRONMENTS

from story_role_context_engine import (
    ENVIRONMENT_CONTEXTS,
    build_role_context
)


class StoryRoleContextTests(unittest.TestCase):

    def test_all_environments(self):
        self.assertEqual(
            set(ENVIRONMENT_CONTEXTS),
            set(ENVIRONMENTS)
        )

    def test_two_roles_per_environment(self):
        for roles in ENVIRONMENT_CONTEXTS.values():
            self.assertEqual(len(roles), 2)

    def test_distinct_roles(self):
        for roles in ENVIRONMENT_CONTEXTS.values():
            self.assertNotEqual(roles[0], roles[1])

    def test_classroom(self):
        self.assertEqual(
            ENVIRONMENT_CONTEXTS["classroom"],
            ("teacher", "student")
        )

    def test_office(self):
        self.assertEqual(
            ENVIRONMENT_CONTEXTS["office"],
            ("manager", "employee")
        )

    def test_context_generation(self):
        context = build_role_context()
        self.assertEqual(
            len(context["environment_defaults"]), 8
        )

    def test_user_override_instruction(self):
        context = build_role_context()
        self.assertTrue(
            any(
                "override" in instruction
                for instruction in context["instructions"]
            )
        )

    def test_independent_context(self):
        first = build_role_context()
        first["environment_defaults"].clear()
        second = build_role_context()
        self.assertEqual(
            len(second["environment_defaults"]), 8
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
