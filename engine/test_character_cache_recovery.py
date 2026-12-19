import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

import character_cache_recovery_engine as engine


class CacheRecoveryTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.asset = self.root / "test_01.blend"
        self.preview = self.root / "preview.png"
        self.cache = self.root / "cache.json"
        self.registry = self.root / "registry.json"

        self.asset.write_bytes(b"original asset")
        self.preview.write_bytes(b"original preview")
        self.cache.write_bytes(b"original cache")
        self.registry.write_bytes(b"original registry")

        self.entry = {
            "id": "test_01",
            "asset": str(self.asset),
            "preview": str(self.preview)
        }

        self.library = {
            "test_01": self.entry
        }

        replacements = {
            "BACKUPS": self.root / "backups",
            "CACHE_FILE": self.cache,
            "REGISTRY_FILE": self.registry
        }

        for name, value in replacements.items():

            patcher = patch.object(engine, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

        patcher = patch.object(
            engine,
            "load_library",
            return_value=self.library
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def generate_asset(self, **kwargs):

        self.asset.write_bytes(b"recovered asset")
        self.cache.write_bytes(b"updated cache")
        self.registry.write_bytes(b"updated registry")

    def fail_generation(self, **kwargs):

        self.asset.write_bytes(b"damaged asset")
        self.cache.write_bytes(b"damaged cache")
        self.registry.write_bytes(b"damaged registry")
        self.preview.write_bytes(b"damaged preview")

        raise RuntimeError("Simulated generation failure")

    def test_valid_reuse(self):

        with patch.object(
            engine, "check_cache", return_value="VALID"
        ), patch.object(
            engine, "generate_character"
        ) as generator:

            result = engine.ensure_character_ready(
                "test_01"
            )

            self.assertEqual(result["action"], "REUSED")
            generator.assert_not_called()

    def test_untracked_reuse(self):

        with patch.object(
            engine, "check_cache", return_value="UNTRACKED"
        ), patch.object(
            engine, "generate_character"
        ) as generator:

            result = engine.ensure_character_ready(
                "test_01"
            )

            self.assertEqual(result["action"], "REUSED")
            generator.assert_not_called()

    def verify_recovery(self, status):

        with patch.object(
            engine,
            "check_cache",
            side_effect=[status, "VALID"]
        ), patch.object(
            engine,
            "generate_character",
            side_effect=self.generate_asset
        ) as generator:

            result = engine.ensure_character_ready(
                "test_01",
                blender="mock_blender"
            )

            self.assertEqual(
                result["action"], "RECOVERED"
            )

            self.assertEqual(
                result["final_status"], "VALID"
            )

            self.assertEqual(
                self.asset.read_bytes(),
                b"recovered asset"
            )

            self.assertTrue(
                Path(result["backup"]).is_dir()
            )

            generator.assert_called_once()

    def test_stale_recovery(self):

        self.verify_recovery("STALE")

    def test_missing_recovery(self):

        self.asset.unlink()

        self.verify_recovery("MISSING")

    def test_invalid_recovery(self):

        self.asset.write_bytes(b"")

        self.verify_recovery("INVALID")

    def test_failure_rollback(self):

        with patch.object(
            engine,
            "check_cache",
            return_value="STALE"
        ), patch.object(
            engine,
            "generate_character",
            side_effect=self.fail_generation
        ):

            with self.assertRaises(RuntimeError):

                engine.ensure_character_ready(
                    "test_01",
                    blender="mock_blender"
                )

        self.assertEqual(
            self.asset.read_bytes(),
            b"original asset"
        )

        self.assertEqual(
            self.cache.read_bytes(),
            b"original cache"
        )

        self.assertEqual(
            self.registry.read_bytes(),
            b"original registry"
        )

        self.assertEqual(
            self.preview.read_bytes(),
            b"original preview"
        )

    def test_missing_asset_failure_rollback(self):

        self.asset.unlink()

        with patch.object(
            engine,
            "check_cache",
            return_value="MISSING"
        ), patch.object(
            engine,
            "generate_character",
            side_effect=self.fail_generation
        ):

            with self.assertRaises(RuntimeError):

                engine.ensure_character_ready(
                    "test_01",
                    blender="mock_blender"
                )

        self.assertFalse(self.asset.exists())

        self.assertEqual(
            self.cache.read_bytes(),
            b"original cache"
        )

        self.assertEqual(
            self.registry.read_bytes(),
            b"original registry"
        )

    def test_failed_validation_rollback(self):

        with patch.object(
            engine,
            "check_cache",
            side_effect=["STALE", "INVALID"]
        ), patch.object(
            engine,
            "generate_character",
            side_effect=self.generate_asset
        ):

            with self.assertRaises(RuntimeError):

                engine.ensure_character_ready(
                    "test_01",
                    blender="mock_blender"
                )

        self.assertEqual(
            self.asset.read_bytes(),
            b"original asset"
        )

        self.assertEqual(
            self.cache.read_bytes(),
            b"original cache"
        )

    def test_unknown_character(self):

        with self.assertRaises(RuntimeError):

            engine.ensure_character_ready(
                "unknown_01"
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)