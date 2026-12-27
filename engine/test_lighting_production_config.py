import os
import unittest

from unittest.mock import patch

from lighting_production_config import (
    LightingProductionConfig
)


class LightingProductionConfigTests(unittest.TestCase):

    def setUp(self):

        self.engine = LightingProductionConfig

        self.enabled = {
            "enabled": True,
            "mood": "warm",
            "separation": "balanced",
            "gpu_profile": "quality"
        }

    def test_default_settings(self):

        with patch.dict(os.environ, {}, clear=True):

            self.assertEqual(
                self.engine.from_environment(),
                self.engine.DEFAULTS
            )

    def test_explicit_detection(self):

        with patch.dict(os.environ, {}, clear=True):

            self.assertFalse(
                self.engine.explicitly_requested()
            )

            os.environ[
                "TOONFORGE_CINEMATIC_LIGHTING"
            ] = "1"

            self.assertTrue(
                self.engine.explicitly_requested()
            )

    def test_enabled_settings(self):

        with patch.dict(os.environ, {}, clear=True):

            environment = (
                self.engine.production_environment(
                    self.enabled
                )
            )

            os.environ.update(environment)

            self.assertEqual(
                self.engine.from_environment(),
                self.enabled
            )

    def test_invalid_boolean(self):

        with patch.dict(
            os.environ,
            {
                "TOONFORGE_CINEMATIC_LIGHTING": "yes"
            },
            clear=True
        ):

            with self.assertRaises(ValueError):

                self.engine.from_environment()

    def test_invalid_mood(self):

        settings = dict(
            self.enabled,
            mood="unknown"
        )

        with self.assertRaises(ValueError):

            self.engine.validate(settings)

    def test_invalid_separation(self):

        settings = dict(
            self.enabled,
            separation="unknown"
        )

        with self.assertRaises(ValueError):

            self.engine.validate(settings)

    def test_invalid_gpu_profile(self):

        settings = dict(
            self.enabled,
            gpu_profile="unknown"
        )

        with self.assertRaises(ValueError):

            self.engine.validate(settings)

    def test_disabled_custom_settings(self):

        settings = dict(
            self.enabled,
            enabled=False
        )

        with self.assertRaises(ValueError):

            self.engine.validate(settings)

    def test_invalid_fields(self):

        settings = dict(
            self.enabled,
            unknown=True
        )

        with self.assertRaises(ValueError):

            self.engine.validate(settings)

    def test_invalid_boolean_type(self):

        settings = dict(
            self.enabled,
            enabled=1
        )

        with self.assertRaises(ValueError):

            self.engine.validate(settings)

    def test_new_default_checkpoint(self):

        checkpoint = {}

        result = self.engine.protect(
            checkpoint
        )

        self.assertEqual(
            result,
            self.engine.DEFAULTS
        )

        self.assertEqual(
            checkpoint["lighting_production_version"],
            1
        )

    def test_new_enabled_checkpoint(self):

        checkpoint = {}

        result = self.engine.protect(
            checkpoint,
            requested=self.enabled
        )

        self.assertEqual(
            result,
            self.enabled
        )

        self.assertEqual(
            checkpoint["lighting_production"],
            self.enabled
        )

    def test_resume_saved_settings(self):

        checkpoint = {}

        self.engine.protect(
            checkpoint,
            requested=self.enabled
        )

        result = self.engine.protect(
            checkpoint,
            existing=True
        )

        self.assertEqual(
            result,
            self.enabled
        )

    def test_resume_matching_settings(self):

        checkpoint = {}

        self.engine.protect(
            checkpoint,
            requested=self.enabled
        )

        self.assertEqual(
            self.engine.protect(
                checkpoint,
                requested=self.enabled,
                existing=True
            ),
            self.enabled
        )

    def test_resume_changed_settings(self):

        checkpoint = {}

        self.engine.protect(
            checkpoint,
            requested=self.enabled
        )

        changed = dict(
            self.enabled,
            mood="cool"
        )

        with self.assertRaises(RuntimeError):

            self.engine.protect(
                checkpoint,
                requested=changed,
                existing=True
            )

    def test_legacy_checkpoint(self):

        checkpoint = {}

        self.assertIsNone(
            self.engine.protect(
                checkpoint,
                existing=True
            )
        )

        self.assertEqual(checkpoint, {})

    def test_legacy_configuration_rejection(self):

        with self.assertRaises(RuntimeError):

            self.engine.protect(
                {},
                requested=self.enabled,
                existing=True
            )

    def test_version_mismatch(self):

        checkpoint = {
            "lighting_production": self.enabled,
            "lighting_production_version": 999
        }

        with self.assertRaises(RuntimeError):

            self.engine.protect(
                checkpoint,
                existing=True
            )

    def test_incomplete_checkpoint(self):

        checkpoint = {
            "lighting_production": self.enabled
        }

        with self.assertRaises(RuntimeError):

            self.engine.protect(
                checkpoint,
                existing=True
            )

    def test_environment_copy(self):

        with patch.dict(
            os.environ,
            {"PROTECTED_VALUE": "original"},
            clear=True
        ):

            environment = (
                self.engine.production_environment(
                    self.enabled
                )
            )

            self.assertEqual(
                environment["PROTECTED_VALUE"],
                "original"
            )

            self.assertEqual(
                dict(os.environ),
                {"PROTECTED_VALUE": "original"}
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)
